"""Upgrades settings of schema 10 to 11."""

from src.config.i_settings_upgrade_step import ISettingsUpgradeStep
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants


class SettingsUpgradeV10(ISettingsUpgradeStep):
    """The class of the computer is no setting any more: the app looks at the computer."""

    @staticmethod
    def s_Upgrade(document: dict[str, object]) -> bool:
        """Drop the saved class; it was "high" for everybody who never used the test bar."""
        try:
            raw_global = document.get(SettingsJsonKeys.GLOBAL)
            if isinstance(raw_global, dict):
                raw_global.pop(SettingsSchemaConstants.REMOVED_HARDWARE_TIER, None)
            return True
        except Exception:
            return False
        finally:
            pass
