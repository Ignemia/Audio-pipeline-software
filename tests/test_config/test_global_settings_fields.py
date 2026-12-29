"""Refused global setting values and the old names of the device and buffer fields."""

import json
from pathlib import Path

import pytest

from src.config import (
    GlobalSettingsModel,
    LocalJsonSettingsRepository,
    SettingsJsonKeys,
    SettingsSchemaConstants,
)
from src.dsp_core import StatusCode

LEGACY_DEFAULT_OUTPUT = "Browser Page Output (OS Default)"  # as older versions saved it
BAD_KEY = SettingsSchemaConstants.MSG_INVALID_KEY


class TestGlobalSettingsFields:
    """Each value is refused with its own message; old names are still read."""

    @pytest.mark.parametrize(
        ("key", "value", "message"),
        [
            (SettingsJsonKeys.APP_MODE, "expert", SettingsSchemaConstants.MSG_INVALID_APP_MODE),
            (
                SettingsJsonKeys.ACTIVE_OVERARCHING,
                "loudest",
                SettingsSchemaConstants.MSG_INVALID_OVERARCHING,
            ),
            (
                SettingsJsonKeys.HARDWARE_TIER,
                "quantum",
                SettingsSchemaConstants.MSG_INVALID_HARDWARE_TIER,
            ),
            (
                SettingsJsonKeys.USAGE_PROFILE,
                "nobody",
                SettingsSchemaConstants.MSG_INVALID_PROFILE,
            ),
            (
                SettingsJsonKeys.INPUT_DEVICE_INDEX,
                "two",
                SettingsSchemaConstants.MSG_INVALID_DEVICE_INDEX,
            ),
            (
                SettingsJsonKeys.MASTER_OUTPUT_DEVICE,
                3,
                BAD_KEY.format(key=SettingsJsonKeys.MASTER_OUTPUT_DEVICE),
            ),
            (
                SettingsJsonKeys.MONITOR_OUTPUT_TARGET,
                "speaker",
                BAD_KEY.format(key=SettingsJsonKeys.MONITOR_OUTPUT_TARGET),
            ),
            (
                SettingsJsonKeys.USER_VIRTUAL_OUTPUTS,
                "cable",
                BAD_KEY.format(key=SettingsJsonKeys.USER_VIRTUAL_OUTPUTS),
            ),
        ],
    )
    def test_a_wrong_value_is_refused(self, key: str, value: object, message: str) -> None:
        """A patch with this value gives no new settings."""
        try:
            result = GlobalSettingsModel().m_with_updates({key: value})
            assert result.m_get_data() is None
            assert result.m_get_code() == StatusCode.INVALID_PARAMETER
            assert result.m_get_message() == message
        except Exception:
            raise
        finally:
            pass

    def test_a_blank_sound_system_keeps_the_known_one(self) -> None:
        """A file may hold an empty text there; it is no reason to refuse the settings."""
        try:
            key = SettingsJsonKeys.INPUT_DEVICE_HOST_API
            before = GlobalSettingsModel().m_to_dict()
            after = GlobalSettingsModel().m_with_updates({key: " "}).m_get_data()
            assert after is not None and after.m_to_dict() == before
        except Exception:
            raise
        finally:
            pass

    def test_a_file_with_the_old_names_keeps_microphone_and_headphones(
        self, tmp_path: Path
    ) -> None:
        """mic, phones and buffer are read into the fields of today."""
        try:
            repository = LocalJsonSettingsRepository(config_dir=tmp_path)
            raw = {
                SettingsJsonKeys.SCHEMA_VERSION: SettingsSchemaConstants.CURRENT_SCHEMA_VERSION,
                SettingsJsonKeys.GLOBAL: {
                    SettingsJsonKeys.MIC_ALIAS: "Desk Mic",
                    SettingsJsonKeys.PHONES_ALIAS: "Desk Phones",
                    SettingsJsonKeys.BUFFER_ALIAS: 256,
                },
            }
            repository.m_get_settings_path().write_text(json.dumps(raw), encoding="utf-8")

            outcome = repository.m_load().m_get_data()

            assert outcome is not None
            loaded = outcome.m_get_document().m_get_global_settings()
            assert loaded.m_get_input_device_name() == "Desk Mic"
            assert loaded.m_to_dict()[SettingsJsonKeys.MONITOR_DEVICE_NAME] == "Desk Phones"
            assert loaded.m_get_buffer_size().value == 256
        except Exception:
            raise
        finally:
            pass

    def test_the_old_text_of_the_default_output_reads_as_the_default(self) -> None:
        """The default is saved as an empty name, so the words on the page can change."""
        try:
            legacy: dict[str, object] = {
                SettingsJsonKeys.MONITOR_DEVICE_NAME: LEGACY_DEFAULT_OUTPUT
            }
            older = GlobalSettingsModel().m_with_updates(legacy).m_get_data()
            assert older is not None
            assert older.m_get_monitor_device_name() == ""
            assert GlobalSettingsModel().m_get_monitor_device_name() == ""
        except Exception:
            raise
        finally:
            pass
