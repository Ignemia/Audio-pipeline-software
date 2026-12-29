"""Upgrades settings of schema 7 to 8."""

from src.common import JsonNumber
from src.config.i_settings_upgrade_step import ISettingsUpgradeStep
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_upgrade_helper import SettingsUpgradeHelper
from src.dsp_core import NodeIds


class SettingsUpgradeV7(ISettingsUpgradeStep):
    """A chosen old equalizer preset becomes Custom; the curve stays."""

    # Written down here: a later change of the equalizer must not change what this step does.
    KEY_GAINS: str = "gains"
    FLAT_PRESET: str = "flat"

    @staticmethod
    def s_Upgrade(document: dict[str, object]) -> bool:
        """Turn a chosen old EQ preset into Custom; the curve stays."""
        try:
            raw_nodes = document.get(SettingsJsonKeys.NODES)
            return not isinstance(raw_nodes, dict) or SettingsUpgradeV7.c_DropOldPreset(raw_nodes)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_DropOldPreset(raw_nodes: dict[str, object]) -> bool:
        """Old preset names mean other curves now, so they become Custom.

        "flat" keeps its name while the saved curve really is flat.
        """
        try:
            for entry in SettingsUpgradeHelper.s_NodeEntries(raw_nodes, NodeIds.EQ):
                params = entry.get(SettingsJsonKeys.PARAMS)
                gains = None
                legacy_name = None
                if isinstance(params, dict):
                    gains = params.get(SettingsUpgradeV7.KEY_GAINS)
                    legacy_name = params.pop(SettingsJsonKeys.ACTIVE_PRESET_LEGACY, None)
                name = entry.get(SettingsJsonKeys.ACTIVE_PRESET) or legacy_name
                still_flat = (
                    name == SettingsUpgradeV7.FLAT_PRESET
                    and isinstance(gains, list)
                    and bool(gains)
                    and all(JsonNumber.s_Float(gain) == 0 for gain in gains)
                )
                if name is not None:
                    entry[SettingsJsonKeys.ACTIVE_PRESET] = name if still_flat else None
            return True
        except Exception as exc:
            raise RuntimeError("Failed to rename the equalizer preset") from exc
        finally:
            pass
