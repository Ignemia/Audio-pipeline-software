"""Unit tests for versioned settings schema, bounds clamping, defaults parity, and migration."""

from src.audio.engine import BufferSizePreset
from src.config.schema import (
    DefaultSettingsFactory,
    GlobalSettingsModel,
    HardwareTier,
    NodePosition2D,
    NodeSettingsModel,
    NumericClampHelper,
    OverarchingPresetId,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    SettingsSchemaMigrator,
    UiWindowSettings,
    UserSettingsDocument,
)
from src.dsp_core import NodeConfigMode, StatusCode
from src.dsp_graph import GraphEdge


class TestSettingsSchema:
    """Validates DTO serialization, bounds clamping, NaN/bool guards, and schema migration."""

    def test_default_factory_parity_with_mockup(self) -> None:
        doc = DefaultSettingsFactory.create_default_document()
        nodes = doc.get_nodes()
        active = doc.get_active_nodes()
        assert len(nodes) == 11
        assert len(active) == 9
        assert "aec" in active
        assert active.index("aec") < active.index("gate")
        assert "anc_input" not in active
        assert "anc_filter" not in active
        assert len(doc.get_edges()) == 8
        assert doc.get_global_settings().get_buffer_size() == BufferSizePreset.BALANCED
        assert doc.get_global_settings().get_app_mode() == NodeConfigMode.BASIC
        assert (
            doc.get_global_settings().get_active_overarching() == OverarchingPresetId.CLOSE_BALANCED
        )
        assert doc.get_global_settings().get_hardware_tier() == HardwareTier.HIGH
        assert doc.get_ui().get_width() == 1200
        assert doc.get_ui().get_height() == 800
        assert nodes["gate"].get_params()["thresh"] == -48.0
        gains = nodes["eq"].get_params()["gains"]
        assert isinstance(gains, list) and len(gains) == 10

    def test_full_document_roundtrip_and_lenient_partial_global(self) -> None:
        doc = DefaultSettingsFactory.create_default_document()
        raw = doc.to_dict()
        parsed_res = UserSettingsDocument.from_dict(raw, strict=True)
        assert parsed_res.m_is_ok()
        parsed = parsed_res.m_get_data()
        assert parsed is not None
        assert parsed.to_dict()[SettingsJsonKeys.GLOBAL] == raw[SettingsJsonKeys.GLOBAL]
        assert parsed.to_dict()[SettingsJsonKeys.GRAPH] == raw[SettingsJsonKeys.GRAPH]
        assert parsed.to_dict()[SettingsJsonKeys.UI] == raw[SettingsJsonKeys.UI]

        # Lenient disk load preserves valid global fields even if one field is bad
        partial_bad = {
            SettingsJsonKeys.GLOBAL: {
                SettingsJsonKeys.APP_MODE: "adv",
                SettingsJsonKeys.HARDWARE_TIER: "budget",
                SettingsJsonKeys.BUFFER_SIZE: 999,
            }
        }
        lenient_res = UserSettingsDocument.from_dict(partial_bad, strict=False)
        assert lenient_res.m_is_ok()
        lenient_doc = lenient_res.m_get_data()
        assert lenient_doc is not None
        assert lenient_doc.get_global_settings().get_app_mode() == NodeConfigMode.ADVANCED
        assert lenient_doc.get_global_settings().get_hardware_tier() == HardwareTier.BUDGET
        assert lenient_doc.get_global_settings().get_buffer_size() == BufferSizePreset.BALANCED

        # Strict mode rejects invalid global field
        strict_res = UserSettingsDocument.from_dict(partial_bad, strict=True)
        assert strict_res.m_is_err()

    def test_bounds_clamping_nan_and_bool_rejection(self) -> None:
        pos = NodePosition2D(x=-50.0, y=99999.0)
        assert pos.get_x() == 0.0
        assert pos.get_y() == 10000.0
        assert NodePosition2D.from_dict({"x": float("nan"), "y": 10}).m_is_err()
        assert NodePosition2D.from_dict({"x": "Infinity", "y": 10}).m_is_err()
        assert NumericClampHelper.clamp_float(float("nan"), 0.0, 100.0) == 0.0

        ui = UiWindowSettings(window_width=100, window_height=5000)
        assert ui.get_width() == 720
        assert ui.get_height() == 900

        # Python bool is a subclass of int; NaN/Inf and bools must be rejected
        assert NumericClampHelper.parse_int(True) is None
        assert NumericClampHelper.parse_float(False) is None
        assert NumericClampHelper.parse_int(float("nan")) is None
        assert NumericClampHelper.parse_int(float("inf")) is None
        assert NumericClampHelper.parse_int("128.6") == 129

        bad_global = GlobalSettingsModel().with_updates({SettingsJsonKeys.BUFFER_SIZE: True})
        assert bad_global.m_is_err()
        assert bad_global.m_get_code() == StatusCode.INVALID_PARAMETER

        bad_rate = GlobalSettingsModel().with_updates({SettingsJsonKeys.SAMPLE_RATE: 1000})
        assert bad_rate.m_is_err()

    def test_schema_migration_preset_cleanup_and_future_version_guard(self) -> None:
        legacy_v0: dict[str, object] = {
            SettingsJsonKeys.SCHEMA_VERSION: 0,
            SettingsJsonKeys.APP_MODE: "adv",
            SettingsJsonKeys.BUFFER_SIZE: 256,
        }
        assert SettingsSchemaMigrator.needs_migration(legacy_v0) is True
        mig_res = SettingsSchemaMigrator.migrate(legacy_v0)
        assert mig_res.m_is_ok()
        mig_data = mig_res.m_get_data()
        assert mig_data is not None
        assert (
            mig_data[SettingsJsonKeys.SCHEMA_VERSION]
            == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
        )

        doc_res = UserSettingsDocument.from_dict(mig_data, strict=False)
        assert doc_res.m_is_ok()
        doc = doc_res.m_get_data()
        assert doc is not None
        assert doc.get_global_settings().get_app_mode() == NodeConfigMode.ADVANCED
        assert doc.get_global_settings().get_buffer_size() == BufferSizePreset.STABLE

        # Reject future version
        future_res = SettingsSchemaMigrator.migrate({SettingsJsonKeys.SCHEMA_VERSION: 99})
        assert future_res.m_is_err()
        assert future_res.m_get_code() == StatusCode.INVALID_PARAMETER

        # NodeSettingsModel handles both active_preset and legacy _activePreset cleanup
        node = NodeSettingsModel(node_id="eq").with_updates(
            params={"_activePreset": "clarity", "active_preset": "ignored", "outGain": 1.5}
        )
        assert node.get_active_preset() == "clarity"
        assert "_activePreset" not in node.get_params()
        assert SettingsJsonKeys.ACTIVE_PRESET not in node.get_params()
        assert node.get_params()["outGain"] == 1.5

        cleared = node.with_updates(clear_active_preset=True)
        assert cleared.get_active_preset() is None

    def test_v1_to_v2_to_v3_migration_upgrades_legacy_defaults_and_preserves_custom(self) -> None:
        # 1) Uncustomized legacy M09 --test-env default upgrades V1 -> V2 -> V3:
        # input->aec->gate->output
        v1_test_env: dict[str, object] = {
            SettingsJsonKeys.SCHEMA_VERSION: 1,
            SettingsJsonKeys.GRAPH: {
                SettingsJsonKeys.ACTIVE_NODES: ["input", "output"],
                SettingsJsonKeys.EDGES: [GraphEdge("input", "output").m_to_dict()],
            },
            SettingsJsonKeys.LAYOUT: {
                SettingsJsonKeys.NODE_POSITIONS: {
                    k: {"x": v[0], "y": v[1]}
                    for k, v in SettingsSchemaMigrator.LEGACY_V1_NODE_POSITIONS.items()
                }
            },
        }
        assert SettingsSchemaMigrator.needs_migration(v1_test_env) is True
        res_te = SettingsSchemaMigrator.migrate(v1_test_env)
        assert res_te.m_is_ok()
        mig_te = res_te.m_get_data()
        assert mig_te is not None
        assert (
            mig_te[SettingsJsonKeys.SCHEMA_VERSION]
            == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
        )
        doc_te = UserSettingsDocument.from_dict(mig_te).m_get_data()
        assert doc_te is not None
        assert doc_te.get_active_nodes() == ["input", "aec", "gate", "comp", "limiter", "output"]
        assert [(e.m_get_source_id(), e.m_get_target_id()) for e in doc_te.get_edges()] == [
            ("input", "aec"),
            ("aec", "gate"),
            ("gate", "comp"),
            ("comp", "limiter"),
            ("limiter", "output"),
        ]
        assert doc_te.get_node_positions()["node-aec"].get_x() == 260.0
        assert doc_te.get_node_positions()["node-aec"].get_y() == 70.0
        assert doc_te.get_node_positions()["node-gate"].get_x() == 480.0
        assert doc_te.get_node_positions()["node-gate"].get_y() == 70.0

        # 2) Uncustomized legacy 8-node full chain upgrades to 9-node / 8-edge defaults
        v1_full: dict[str, object] = {
            SettingsJsonKeys.SCHEMA_VERSION: 1,
            SettingsJsonKeys.GRAPH: {
                SettingsJsonKeys.ACTIVE_NODES: list(SettingsSchemaMigrator.LEGACY_V1_FULL_NODES),
                SettingsJsonKeys.EDGES: [
                    GraphEdge(s, d).m_to_dict()
                    for s, d in SettingsSchemaMigrator.LEGACY_V1_FULL_EDGES
                ],
            },
        }
        res_full = SettingsSchemaMigrator.migrate(v1_full)
        assert res_full.m_is_ok()
        doc_full = UserSettingsDocument.from_dict(res_full.m_get_data()).m_get_data()
        assert doc_full is not None
        assert len(doc_full.get_active_nodes()) == 9
        assert "aec" in doc_full.get_active_nodes()
        assert len(doc_full.get_edges()) == 8

        # 3) Custom user topology and dragged coordinates are preserved untouched
        v1_custom: dict[str, object] = {
            SettingsJsonKeys.SCHEMA_VERSION: 1,
            SettingsJsonKeys.GRAPH: {
                SettingsJsonKeys.ACTIVE_NODES: ["input", "gate", "output"],
                SettingsJsonKeys.EDGES: [
                    GraphEdge("input", "gate").m_to_dict(),
                    GraphEdge("gate", "output").m_to_dict(),
                ],
            },
            SettingsJsonKeys.LAYOUT: {
                SettingsJsonKeys.NODE_POSITIONS: {
                    "node-gate": {"x": 333.0, "y": 144.0},
                }
            },
        }
        res_custom = SettingsSchemaMigrator.migrate(v1_custom)
        assert res_custom.m_is_ok()
        doc_custom = UserSettingsDocument.from_dict(res_custom.m_get_data()).m_get_data()
        assert doc_custom is not None
        assert doc_custom.get_active_nodes() == ["input", "gate", "output"]
        assert len(doc_custom.get_edges()) == 2
        assert doc_custom.get_node_positions()["node-gate"].get_x() == 333.0
        assert doc_custom.get_node_positions()["node-gate"].get_y() == 144.0

    def test_v2_to_v3_migration_upgrades_default_and_preserves_custom(self) -> None:
        """V2 untouched defaults reorder gate->aec to aec->gate while custom wiring/params survive.
        """
        v2_default: dict[str, object] = {
            SettingsJsonKeys.SCHEMA_VERSION: 2,
            SettingsJsonKeys.GRAPH: {
                SettingsJsonKeys.ACTIVE_NODES: ["input", "gate", "aec", "output"],
                SettingsJsonKeys.EDGES: [
                    GraphEdge("input", "gate").m_to_dict(),
                    GraphEdge("gate", "aec").m_to_dict(),
                    GraphEdge("aec", "output").m_to_dict(),
                ],
            },
            SettingsJsonKeys.LAYOUT: {
                SettingsJsonKeys.NODE_POSITIONS: {
                    "node-gate": {"x": 260.0, "y": 70.0},
                    "node-aec": {"x": 480.0, "y": 70.0},
                }
            },
            SettingsJsonKeys.NODES: {
                "gate": {
                    SettingsJsonKeys.PARAMS: {
                        "thresh": -42.0,
                        "closeThresh": -48.0,
                        "hold": 60,
                        "release": 120,
                        "floor": -80,
                    }
                }
            },
        }
        res_def = SettingsSchemaMigrator.migrate(v2_default)
        assert res_def.m_is_ok()
        mig_def = res_def.m_get_data()
        assert mig_def is not None
        assert (
            mig_def[SettingsJsonKeys.SCHEMA_VERSION]
            == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
        )
        doc_def = UserSettingsDocument.from_dict(mig_def).m_get_data()
        assert doc_def is not None
        assert doc_def.get_active_nodes() == ["input", "aec", "gate", "comp", "limiter", "output"]
        assert [(e.m_get_source_id(), e.m_get_target_id()) for e in doc_def.get_edges()] == [
            ("input", "aec"),
            ("aec", "gate"),
            ("gate", "comp"),
            ("comp", "limiter"),
            ("limiter", "output"),
        ]
        assert doc_def.get_node_positions()["node-aec"].get_x() == 260.0
        assert doc_def.get_node_positions()["node-gate"].get_x() == 480.0
        gate_params = doc_def.get_nodes()["gate"].get_params()
        assert gate_params["thresh"] == -48.0
        assert gate_params["floor"] == -40
        assert gate_params["sidechainEnabled"] is True

        # Customized V2 topology (input->gate->output) and custom gate thresh must be preserved
        v2_custom: dict[str, object] = {
            SettingsJsonKeys.SCHEMA_VERSION: 2,
            SettingsJsonKeys.GRAPH: {
                SettingsJsonKeys.ACTIVE_NODES: ["input", "gate", "aec", "output"],
                SettingsJsonKeys.EDGES: [
                    GraphEdge("input", "gate").m_to_dict(),
                    GraphEdge("gate", "output").m_to_dict(),
                ],
            },
            SettingsJsonKeys.LAYOUT: {
                SettingsJsonKeys.NODE_POSITIONS: {
                    "node-gate": {"x": 310.0, "y": 120.0},
                    "node-aec": {"x": 520.0, "y": 120.0},
                }
            },
            SettingsJsonKeys.NODES: {
                "gate": {
                    SettingsJsonKeys.PARAMS: {
                        "thresh": -39.0,
                        "closeThresh": -45.0,
                        "hold": 60,
                        "release": 120,
                        "floor": -80,
                    }
                }
            },
        }
        res_cust = SettingsSchemaMigrator.migrate(v2_custom)
        assert res_cust.m_is_ok()
        doc_cust = UserSettingsDocument.from_dict(res_cust.m_get_data()).m_get_data()
        assert doc_cust is not None
        assert [(e.m_get_source_id(), e.m_get_target_id()) for e in doc_cust.get_edges()] == [
            ("input", "gate"),
            ("gate", "output"),
        ]
        assert doc_cust.get_node_positions()["node-gate"].get_x() == 310.0
        cust_gate = doc_cust.get_nodes()["gate"].get_params()
        assert cust_gate["thresh"] == -39.0
        assert cust_gate["sidechainEnabled"] is True

        # Permuted V2 active_nodes and out-of-order edges still upgrade cleanly to canonical V3 aec
        # -> gate
        v2_permuted: dict[str, object] = {
            SettingsJsonKeys.SCHEMA_VERSION: 2,
            SettingsJsonKeys.GRAPH: {
                SettingsJsonKeys.ACTIVE_NODES: ["input", "output", "aec", "gate"],
                SettingsJsonKeys.EDGES: [
                    GraphEdge("aec", "output").m_to_dict(),
                    GraphEdge("input", "gate").m_to_dict(),
                    GraphEdge("gate", "aec").m_to_dict(),
                ],
            },
        }
        res_perm = SettingsSchemaMigrator.migrate(v2_permuted)
        assert res_perm.m_is_ok()
        doc_perm = UserSettingsDocument.from_dict(res_perm.m_get_data()).m_get_data()
        assert doc_perm is not None
        assert doc_perm.get_active_nodes() == ["input", "aec", "gate", "comp", "limiter", "output"]
        assert [(e.m_get_source_id(), e.m_get_target_id()) for e in doc_perm.get_edges()] == [
            ("input", "aec"),
            ("aec", "gate"),
            ("gate", "comp"),
            ("comp", "limiter"),
            ("limiter", "output"),
        ]
