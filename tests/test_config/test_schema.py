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
from src.dsp.base import NodeConfigMode, StatusCode


class TestSettingsSchema:
    """Validates DTO serialization, bounds clamping, NaN/bool guards, and schema migration."""

    def test_default_factory_parity_with_mockup(self) -> None:
        doc = DefaultSettingsFactory.create_default_document()
        nodes = doc.get_nodes()
        assert len(nodes) == 11
        assert len(doc.get_active_nodes()) == 8
        assert "aec" not in doc.get_active_nodes()
        assert "anc_input" not in doc.get_active_nodes()
        assert "anc_filter" not in doc.get_active_nodes()
        assert len(doc.get_edges()) == 7
        assert doc.get_global_settings().get_buffer_size() == BufferSizePreset.BALANCED
        assert doc.get_global_settings().get_app_mode() == NodeConfigMode.BASIC
        assert (
            doc.get_global_settings().get_active_overarching()
            == OverarchingPresetId.CLOSE_BALANCED
        )
        assert doc.get_global_settings().get_hardware_tier() == HardwareTier.HIGH
        assert doc.get_ui().get_width() == 1200
        assert doc.get_ui().get_height() == 800
        assert nodes["gate"].get_params()["thresh"] == -42.0
        assert len(nodes["eq"].get_params()["gains"]) == 10  # type: ignore[arg-type]

    def test_full_document_roundtrip_and_lenient_partial_global(self) -> None:
        doc = DefaultSettingsFactory.create_default_document()
        raw = doc.to_dict()
        parsed_res = UserSettingsDocument.from_dict(raw, strict=True)
        assert parsed_res.is_ok()
        parsed = parsed_res.get_data()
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
        assert lenient_res.is_ok()
        lenient_doc = lenient_res.get_data()
        assert lenient_doc is not None
        assert lenient_doc.get_global_settings().get_app_mode() == NodeConfigMode.ADVANCED
        assert lenient_doc.get_global_settings().get_hardware_tier() == HardwareTier.BUDGET
        assert lenient_doc.get_global_settings().get_buffer_size() == BufferSizePreset.BALANCED

        # Strict mode rejects invalid global field
        strict_res = UserSettingsDocument.from_dict(partial_bad, strict=True)
        assert strict_res.is_err()

    def test_bounds_clamping_nan_and_bool_rejection(self) -> None:
        pos = NodePosition2D(x=-50.0, y=99999.0)
        assert pos.get_x() == 0.0
        assert pos.get_y() == 10000.0
        assert NodePosition2D.from_dict({"x": float("nan"), "y": 10}).is_err()
        assert NodePosition2D.from_dict({"x": "Infinity", "y": 10}).is_err()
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
        assert bad_global.is_err()
        assert bad_global.get_code() == StatusCode.INVALID_PARAMETER

        bad_rate = GlobalSettingsModel().with_updates({SettingsJsonKeys.SAMPLE_RATE: 1000})
        assert bad_rate.is_err()

    def test_schema_migration_preset_cleanup_and_future_version_guard(self) -> None:
        legacy_v0: dict[str, object] = {
            SettingsJsonKeys.SCHEMA_VERSION: 0,
            SettingsJsonKeys.APP_MODE: "adv",
            SettingsJsonKeys.BUFFER_SIZE: 256,
        }
        assert SettingsSchemaMigrator.needs_migration(legacy_v0) is True
        mig_res = SettingsSchemaMigrator.migrate(legacy_v0)
        assert mig_res.is_ok()
        mig_data = mig_res.get_data()
        assert mig_data is not None
        assert (
            mig_data[SettingsJsonKeys.SCHEMA_VERSION]
            == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
        )

        doc_res = UserSettingsDocument.from_dict(mig_data, strict=False)
        assert doc_res.is_ok()
        doc = doc_res.get_data()
        assert doc is not None
        assert doc.get_global_settings().get_app_mode() == NodeConfigMode.ADVANCED
        assert doc.get_global_settings().get_buffer_size() == BufferSizePreset.STABLE

        # Reject future version
        future_res = SettingsSchemaMigrator.migrate({SettingsJsonKeys.SCHEMA_VERSION: 99})
        assert future_res.is_err()
        assert future_res.get_code() == StatusCode.INVALID_PARAMETER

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
