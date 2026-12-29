"""Upgrades settings of schema 4 to 5."""

from src.common import JsonNumber
from src.config.i_settings_upgrade_step import ISettingsUpgradeStep
from src.config.numeric_clamp_helper import NumericClampHelper
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_upgrade_helper import SettingsUpgradeHelper
from src.dsp_core import NodeIds
from src.dsp_nodes.denoise import (
    DenoiseConstants,
    DenoiseParameterConfig,
    DenoiseParamKeys,
)


class SettingsUpgradeV4(ISettingsUpgradeStep):
    """The parameters of the former denoise engines are replaced."""

    @staticmethod
    def s_Upgrade(document: dict[str, object]) -> bool:
        """Replace the RNNoise / DeepFilterNet denoise parameters with the M16 set."""
        try:
            raw_nodes = document.get(SettingsJsonKeys.NODES)
            return not isinstance(
                raw_nodes, dict
            ) or SettingsUpgradeV4.c_ReplaceDenoiseParams(raw_nodes)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_ReplaceDenoiseParams(raw_nodes: dict[str, object]) -> bool:
        """Old engines become Automatic, "Off" disables the node; the strength is kept, clamped."""
        try:
            config = DenoiseParameterConfig()
            for entry in SettingsUpgradeHelper.s_NodeEntries(raw_nodes, NodeIds.DENOISE):
                old = entry.get(SettingsJsonKeys.PARAMS)
                old = old if isinstance(old, dict) else {}
                params = config.m_get_defaults()
                if old.get(DenoiseParamKeys.MODEL) == DenoiseConstants.LEGACY_OFF_MODEL:
                    entry[SettingsJsonKeys.ENABLED] = False
                limit = JsonNumber.s_Float(old.get(DenoiseParamKeys.LIMIT))
                if limit is not None:
                    clamped = NumericClampHelper.s_ClampFloat(
                        limit, DenoiseConstants.MIN_LIMIT_DB, DenoiseConstants.MAX_LIMIT_DB
                    )
                    if not config.m_commit(DenoiseParamKeys.LIMIT, clamped, params):
                        return False
                entry[SettingsJsonKeys.PARAMS] = params
            return True
        except Exception as exc:
            raise RuntimeError("Failed to upgrade the denoise parameters") from exc
        finally:
            pass
