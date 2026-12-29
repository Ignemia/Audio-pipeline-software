"""Upgrades settings of schema 0 to 1."""

from src.config.i_settings_upgrade_step import ISettingsUpgradeStep
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants


class SettingsUpgradeV0(ISettingsUpgradeStep):
    """The flat keys of the first files move into the global section."""

    @staticmethod
    def s_Upgrade(document: dict[str, object]) -> bool:
        """Move v0 flat keys into the global section and add the other sections."""
        try:
            global_sec = document.get(SettingsJsonKeys.GLOBAL)
            if not isinstance(global_sec, dict):
                global_sec = {}
                document[SettingsJsonKeys.GLOBAL] = global_sec
            for flat_key in (
                SettingsJsonKeys.APP_MODE,
                SettingsSchemaConstants.REMOVED_OVERARCHING,
                SettingsSchemaConstants.REMOVED_HARDWARE_TIER,
                SettingsJsonKeys.BUFFER_SIZE,
                SettingsJsonKeys.BUFFER_ALIAS,
                SettingsJsonKeys.MIC_ALIAS,
                SettingsJsonKeys.INPUT_DEVICE_NAME,
            ):
                if flat_key in document and flat_key not in global_sec:
                    global_sec[flat_key] = document.pop(flat_key)

            document.setdefault(SettingsJsonKeys.NODES, {})
            document.setdefault(SettingsJsonKeys.GRAPH, {})
            document.setdefault(SettingsJsonKeys.LAYOUT, {})
            document.setdefault(SettingsJsonKeys.UI, {})
            return True
        except Exception as exc:
            raise RuntimeError("Failed to move the flat keys") from exc
        finally:
            pass
