"""Upgrades settings of schema 11 to 12."""

from src.config.enums import UsageProfile
from src.config.i_settings_upgrade_step import ISettingsUpgradeStep
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants


class SettingsUpgradeV11(ISettingsUpgradeStep):
    """There is one list of ready-made setups; the second one, of the settings page, is gone."""

    @staticmethod
    def s_Upgrade(document: dict[str, object]) -> bool:
        """Drop the preset of the settings page; every value of the nodes stays as it is.

        Such a preset was chosen after the setup and replaced its values, so the page has to show
        "Custom". An unanswered question stays unanswered.
        """
        try:
            raw_global = document.get(SettingsJsonKeys.GLOBAL)
            if not isinstance(raw_global, dict):
                return True
            preset = raw_global.pop(SettingsSchemaConstants.REMOVED_OVERARCHING, None)
            own_values = SettingsSchemaConstants.OVERARCHING_OWN_VALUES
            if not isinstance(preset, str) or preset.strip().lower() == own_values:
                return True
            setup = UsageProfile.s_TryFromStr(raw_global.get(SettingsJsonKeys.USAGE_PROFILE))
            if setup is not None and setup.m_is_setup():
                raw_global[SettingsJsonKeys.USAGE_PROFILE] = UsageProfile.SKIPPED.value
            return True
        except Exception:
            return False
        finally:
            pass
