"""Unit tests for versioned settings schema, bounds clamping, defaults parity, and migration."""

from itertools import pairwise
from typing import Any

import pytest

from src.audio import BufferSizePreset
from src.config import (
    DefaultSettingsFactory,
    GlobalSettingsModel,
    HardwareTier,
    InMemorySettingsRepository,
    NodePosition2D,
    NodeSettingsModel,
    NumericClampHelper,
    OverarchingPresetId,
    PipelineStateStoreService,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    SettingsSchemaMigrator,
    SettingsUpgradeV1,
    SettingsUpgradeV2,
    UiWindowSettings,
    UserSettingsDocument,
)
from src.dsp_core import NodeConfigMode, StatusCode
from src.dsp_graph import GraphEdge
from tests.support.eq_preset_library_rig import EqPresetLibraryRig
from tests.support.strict_refusal_cases import StrictRefusalCases


class TestSettingsSchema:
    """Validates DTO serialization, bounds clamping, NaN/bool guards, and schema migration."""

    def test_default_factory_parity_with_mockup(self) -> None:
        """Verify factory defaults match baseline active graph, presets, and EQ bands."""
        try:
            doc = DefaultSettingsFactory.s_CreateDefaultDocument()
            nodes = doc.m_get_nodes()
            active = doc.m_get_active_nodes()
            assert len(nodes) == 12
            assert len(active) == 10
            assert "aec" in active
            assert active.index("gate") < active.index("aec") < active.index("speech_gate")
            assert "anc_input" not in active
            assert "anc_filter" not in active
            assert len(doc.m_get_edges()) == 9
            assert doc.m_get_global_settings().m_get_buffer_size() == BufferSizePreset.LOW_LATENCY
            assert doc.m_get_global_settings().m_get_app_mode() == NodeConfigMode.BASIC
            assert (
                doc.m_get_global_settings().m_get_active_overarching()
                == OverarchingPresetId.CLOSE_BALANCED
            )
            assert doc.m_get_global_settings().m_get_hardware_tier() == HardwareTier.HIGH
            assert doc.m_get_ui().m_get_width() == 1200
            assert doc.m_get_ui().m_get_height() == 800
            assert nodes["gate"].m_get_params()["thresh"] == -48.0
            gains = nodes["eq"].m_get_params()["gains"]
            assert isinstance(gains, list) and len(gains) == 10
        except Exception:
            raise
        finally:
            pass

    def test_full_document_roundtrip_and_lenient_partial_global(self) -> None:
        """Verify strict round-trip serialization and lenient partial global fallback."""
        try:
            doc = DefaultSettingsFactory.s_CreateDefaultDocument()
            raw: dict[str, Any] = doc.m_to_dict()
            raw["global"]["buffer_size"] = 256
            raw["nodes"]["gate"]["params"]["thresh"] = -31.0
            raw["layout"]["node_positions"]["node-gate"] = {"x": 12.0, "y": 34.0}
            raw["ui"]["window_width"] = 1500
            raw["eq_presets"] = {
                "own": [
                    {
                        "id": "p-mine",
                        "title": "My Voice",
                        "hidden": False,
                        "curve": EqPresetLibraryRig.s_Curve(),
                    }
                ],
                "hidden": ["radio"],
            }
            assert raw != doc.m_to_dict()
            parsed_res = UserSettingsDocument.s_FromDict(raw, strict=True)
            assert parsed_res.m_is_ok()
            parsed = parsed_res.m_get_data()
            assert parsed is not None
            assert parsed.m_to_dict() == raw

            partial_bad = {
                SettingsJsonKeys.GLOBAL: {
                    SettingsJsonKeys.APP_MODE: "adv",
                    SettingsJsonKeys.HARDWARE_TIER: "budget",
                    SettingsJsonKeys.BUFFER_SIZE: 999,
                }
            }
            lenient_res = UserSettingsDocument.s_FromDict(partial_bad, strict=False)
            assert lenient_res.m_is_ok()
            lenient_doc = lenient_res.m_get_data()
            assert lenient_doc is not None
            assert lenient_doc.m_get_global_settings().m_get_app_mode() == NodeConfigMode.ADVANCED
            assert lenient_doc.m_get_global_settings().m_get_hardware_tier() == HardwareTier.BUDGET
            assert (
                lenient_doc.m_get_global_settings().m_get_buffer_size()
                == BufferSizePreset.LOW_LATENCY
            )

            strict_res = UserSettingsDocument.s_FromDict(partial_bad, strict=True)
            assert strict_res.m_is_err()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("broken", "message"),
        [case[1:] for case in StrictRefusalCases.CASES],
        ids=[case[0] for case in StrictRefusalCases.CASES],
    )
    def test_a_replacement_with_a_broken_section_is_refused(
        self, broken: dict[str, object], message: str
    ) -> None:
        """Verify a strict replacement names the broken section and the store keeps its own."""
        try:
            store = PipelineStateStoreService(repository=InMemorySettingsRepository())
            assert store.m_initialize().m_is_ok()
            before = store.m_get_document_snapshot().m_to_dict()

            refused = store.m_replace_document({**before, **broken}, strict=True)

            assert refused.m_is_err()
            assert refused.m_get_code() == StatusCode.INVALID_PARAMETER
            assert refused.m_get_message().startswith(message)
            assert store.m_get_document_snapshot().m_to_dict() == before
            assert store.m_shutdown().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_bounds_clamping_nan_and_bool_rejection(self) -> None:
        """Verify coordinate clamping, NaN/Inf rejection, and strict boolean guards."""
        try:
            pos = NodePosition2D(x=-50.0, y=99999.0)
            assert pos.m_get_x() == 0.0
            assert pos.m_get_y() == 10000.0
            assert NodePosition2D.s_FromDict({"x": float("nan"), "y": 10}).m_is_err()
            assert NodePosition2D.s_FromDict({"x": "Infinity", "y": 10}).m_is_err()
            assert NumericClampHelper.s_ClampFloat(float("nan"), 0.0, 100.0) == 0.0

            ui = UiWindowSettings(window_width=100, window_height=5000)
            assert ui.m_get_width() == 720
            assert ui.m_get_height() == 900

            assert NumericClampHelper.s_ParseInt(True) is None
            assert NumericClampHelper.s_ParseFloat(False) is None
            assert NumericClampHelper.s_ParseInt(float("nan")) is None
            assert NumericClampHelper.s_ParseInt(float("inf")) is None
            assert NumericClampHelper.s_ParseInt("128.6") == 129

            bad_global = GlobalSettingsModel().m_with_updates({SettingsJsonKeys.BUFFER_SIZE: True})
            assert bad_global.m_is_err()
            assert bad_global.m_get_code() == StatusCode.INVALID_PARAMETER

            bad_rate = GlobalSettingsModel().m_with_updates({SettingsJsonKeys.SAMPLE_RATE: 1000})
            assert bad_rate.m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_schema_migration_preset_cleanup_and_future_version_guard(self) -> None:
        """Verify V0 migration, future schema guard, and preset key cleanup."""
        try:
            legacy_v0: dict[str, object] = {
                SettingsJsonKeys.SCHEMA_VERSION: 0,
                SettingsJsonKeys.APP_MODE: "adv",
                SettingsJsonKeys.BUFFER_SIZE: 256,
            }
            assert SettingsSchemaMigrator.s_NeedsMigration(legacy_v0) is True
            mig_res = SettingsSchemaMigrator.s_Migrate(legacy_v0)
            assert mig_res.m_is_ok()
            mig_data = mig_res.m_get_data()
            assert mig_data is not None
            assert (
                mig_data[SettingsJsonKeys.SCHEMA_VERSION]
                == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            )

            doc_res = UserSettingsDocument.s_FromDict(mig_data, strict=False)
            assert doc_res.m_is_ok()
            doc = doc_res.m_get_data()
            assert doc is not None
            assert doc.m_get_global_settings().m_get_app_mode() == NodeConfigMode.ADVANCED
            assert doc.m_get_global_settings().m_get_buffer_size() == BufferSizePreset.BALANCED

            future_res = SettingsSchemaMigrator.s_Migrate({SettingsJsonKeys.SCHEMA_VERSION: 99})
            assert future_res.m_is_err()
            assert future_res.m_get_code() == StatusCode.INVALID_PARAMETER

            node = NodeSettingsModel.s_FromDict(
                "eq",
                {"params": {"_activePreset": "clarity", "active_preset": "no", "outGain": 1.5}},
            ).m_get_data()
            assert node is not None
            assert node.m_get_active_preset() == "clarity"
            assert "_activePreset" not in node.m_get_params()
            assert SettingsJsonKeys.ACTIVE_PRESET not in node.m_get_params()
            assert node.m_get_params()["outGain"] == 1.5

            cleared = node.m_with_updates(active_preset=None)
            assert cleared.m_get_active_preset() is None
        except Exception:
            raise
        finally:
            pass

    def test_v1_to_v2_to_v3_migration_upgrades_legacy_defaults_and_preserves_custom(self) -> None:
        """Verify V1 default chains upgrade cleanly while custom layouts survive intact."""
        try:
            v1_test_env: dict[str, object] = {
                SettingsJsonKeys.SCHEMA_VERSION: 1,
                SettingsJsonKeys.GRAPH: {
                    SettingsJsonKeys.ACTIVE_NODES: ["input", "output"],
                    SettingsJsonKeys.EDGES: [GraphEdge("input", "output").m_to_dict()],
                },
                SettingsJsonKeys.LAYOUT: {
                    SettingsJsonKeys.NODE_POSITIONS: {
                        k: {"x": v[0], "y": v[1]}
                        for k, v in SettingsUpgradeV1.OLD_NODE_POSITIONS.items()
                    }
                },
            }
            assert SettingsSchemaMigrator.s_NeedsMigration(v1_test_env) is True
            res_te = SettingsSchemaMigrator.s_Migrate(v1_test_env)
            assert res_te.m_is_ok()
            mig_te = res_te.m_get_data()
            assert mig_te is not None
            assert (
                mig_te[SettingsJsonKeys.SCHEMA_VERSION]
                == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            )
            doc_te = UserSettingsDocument.s_FromDict(mig_te).m_get_data()
            assert doc_te is not None
            assert doc_te.m_get_active_nodes() == [
                "input",
                "aec",
                "gate",
                "comp",
                "limiter",
                "output",
            ]
            assert [(e.m_get_source_id(), e.m_get_target_id()) for e in doc_te.m_get_edges()] == [
                ("input", "aec"),
                ("aec", "gate"),
                ("gate", "comp"),
                ("comp", "limiter"),
                ("limiter", "output"),
            ]
            assert doc_te.m_get_node_positions()["node-aec"].m_get_x() == 647.6
            assert doc_te.m_get_node_positions()["node-aec"].m_get_y() == 40.0
            assert doc_te.m_get_node_positions()["node-gate"].m_get_x() == 376.9
            assert doc_te.m_get_node_positions()["node-gate"].m_get_y() == 40.0

            v1_full: dict[str, object] = {
                SettingsJsonKeys.SCHEMA_VERSION: 1,
                SettingsJsonKeys.GRAPH: {
                    SettingsJsonKeys.ACTIVE_NODES: list(
                        SettingsUpgradeV1.OLD_FULL_NODES
                    ),
                    SettingsJsonKeys.EDGES: [
                        GraphEdge(s, d).m_to_dict()
                        for s, d in pairwise(SettingsUpgradeV1.OLD_FULL_NODES)
                    ],
                },
            }
            res_full = SettingsSchemaMigrator.s_Migrate(v1_full)
            assert res_full.m_is_ok()
            doc_full = UserSettingsDocument.s_FromDict(res_full.m_get_data()).m_get_data()
            assert doc_full is not None
            assert len(doc_full.m_get_active_nodes()) == 10
            assert "aec" in doc_full.m_get_active_nodes()
            assert len(doc_full.m_get_edges()) == 9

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
            res_custom = SettingsSchemaMigrator.s_Migrate(v1_custom)
            assert res_custom.m_is_ok()
            doc_custom = UserSettingsDocument.s_FromDict(res_custom.m_get_data()).m_get_data()
            assert doc_custom is not None
            assert doc_custom.m_get_active_nodes() == ["input", "gate", "output"]
            assert len(doc_custom.m_get_edges()) == 2
            assert doc_custom.m_get_node_positions()["node-gate"].m_get_x() == 417.5
            assert doc_custom.m_get_node_positions()["node-gate"].m_get_y() == 127.0
        except Exception:
            raise
        finally:
            pass

    def test_v2_gate_under_its_dom_id_gets_the_new_defaults(self) -> None:
        """Every upgrade step finds a node under both ids, the gate step as well."""
        try:
            legacy: dict[str, object] = dict(SettingsUpgradeV2.OLD_GATE_PARAMS)
            saved: dict[str, object] = {
                SettingsJsonKeys.SCHEMA_VERSION: 2,
                SettingsJsonKeys.NODES: {"node-gate": {SettingsJsonKeys.PARAMS: legacy}},
            }
            migrated = SettingsSchemaMigrator.s_Migrate(saved).m_get_data()
            plain = SettingsSchemaMigrator.s_Migrate(
                {
                    SettingsJsonKeys.SCHEMA_VERSION: 2,
                    SettingsJsonKeys.NODES: {
                        "gate": {
                            SettingsJsonKeys.PARAMS: dict(
                                SettingsUpgradeV2.OLD_GATE_PARAMS
                            )
                        }
                    },
                }
            ).m_get_data()
            assert migrated is not None and plain is not None
            nodes, expected = migrated[SettingsJsonKeys.NODES], plain[SettingsJsonKeys.NODES]
            assert isinstance(nodes, dict) and isinstance(expected, dict)
            assert nodes["node-gate"] == expected["gate"]
        except Exception:
            raise
        finally:
            pass

    def test_v2_to_v3_migration_upgrades_default_and_preserves_custom(self) -> None:
        """V2 untouched defaults reorder gate->aec to aec->gate while custom wiring survives."""
        try:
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
            res_def = SettingsSchemaMigrator.s_Migrate(v2_default)
            assert res_def.m_is_ok()
            mig_def = res_def.m_get_data()
            assert mig_def is not None
            assert (
                mig_def[SettingsJsonKeys.SCHEMA_VERSION]
                == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            )
            doc_def = UserSettingsDocument.s_FromDict(mig_def).m_get_data()
            assert doc_def is not None
            assert doc_def.m_get_active_nodes() == [
                "input",
                "aec",
                "gate",
                "comp",
                "limiter",
                "output",
            ]
            assert [(e.m_get_source_id(), e.m_get_target_id()) for e in doc_def.m_get_edges()] == [
                ("input", "aec"),
                ("aec", "gate"),
                ("gate", "comp"),
                ("comp", "limiter"),
                ("limiter", "output"),
            ]
            assert doc_def.m_get_node_positions()["node-aec"].m_get_x() == 647.6
            assert doc_def.m_get_node_positions()["node-gate"].m_get_x() == 376.9
            gate_params = doc_def.m_get_nodes()["gate"].m_get_params()
            assert gate_params["thresh"] == -48.0
            assert gate_params["floor"] == -40
            assert gate_params["sidechainEnabled"] is True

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
            res_cust = SettingsSchemaMigrator.s_Migrate(v2_custom)
            assert res_cust.m_is_ok()
            doc_cust = UserSettingsDocument.s_FromDict(res_cust.m_get_data()).m_get_data()
            assert doc_cust is not None
            assert [
                (e.m_get_source_id(), e.m_get_target_id()) for e in doc_cust.m_get_edges()
            ] == [
                ("input", "gate"),
                ("gate", "output"),
            ]
            assert doc_cust.m_get_node_positions()["node-gate"].m_get_x() == 389.2
            cust_gate = doc_cust.m_get_nodes()["gate"].m_get_params()
            assert cust_gate["thresh"] == -39.0
            assert cust_gate["sidechainEnabled"] is True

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
            res_perm = SettingsSchemaMigrator.s_Migrate(v2_permuted)
            assert res_perm.m_is_ok()
            doc_perm = UserSettingsDocument.s_FromDict(res_perm.m_get_data()).m_get_data()
            assert doc_perm is not None
            assert doc_perm.m_get_active_nodes() == [
                "input",
                "aec",
                "gate",
                "comp",
                "limiter",
                "output",
            ]
            assert [
                (e.m_get_source_id(), e.m_get_target_id()) for e in doc_perm.m_get_edges()
            ] == [
                ("input", "aec"),
                ("aec", "gate"),
                ("gate", "comp"),
                ("comp", "limiter"),
                ("limiter", "output"),
            ]
        except Exception:
            raise
        finally:
            pass

    def test_every_schema_version_has_its_upgrade_step(self) -> None:
        """A raised version without a step would stamp files that were never upgraded."""
        try:
            assert len(SettingsSchemaMigrator.s_UpgradeSteps()) == (
                SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            )
        except Exception:
            raise
        finally:
            pass
