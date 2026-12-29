"""Upgrades settings of schema 9 to 10."""

from src.config.i_settings_upgrade_step import ISettingsUpgradeStep
from src.config.numeric_clamp_helper import NumericClampHelper
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_upgrade_helper import SettingsUpgradeHelper
from src.dsp_core import NodeIds
from src.dsp_math import DspUnitConverter


class SettingsUpgradeV9(ISettingsUpgradeStep):
    """The step size becomes the learning rate limit it stood for; the internal rate 48 kHz."""

    # Until schema 9 the canceller multiplied the setting and then limited the product.
    OLD_STEP_FACTOR: float = 1.65
    OLD_LOWEST_LIMIT: float = 0.20
    OLD_HIGHEST_LIMIT: float = 0.85
    STEP_DIGITS: int = 9  # finer than the 32-bit samples it is used with
    # Written down here: a later change of the app or the canceller must not change this step.
    KEY_STEP_SIZE: str = "stepSize"
    INTERNAL_RATE: int = 48000

    @staticmethod
    def s_Upgrade(document: dict[str, object]) -> bool:
        """Convert the saved step size, so the canceller learns as before, and the rate."""
        try:
            raw_global = document.get(SettingsJsonKeys.GLOBAL)
            if isinstance(raw_global, dict) and SettingsJsonKeys.SAMPLE_RATE in raw_global:
                raw_global[SettingsJsonKeys.SAMPLE_RATE] = SettingsUpgradeV9.INTERNAL_RATE
            raw_nodes = document.get(SettingsJsonKeys.NODES)
            if not isinstance(raw_nodes, dict):
                return True
            for entry in SettingsUpgradeHelper.s_NodeEntries(raw_nodes, NodeIds.AEC):
                params = entry.get(SettingsJsonKeys.PARAMS)
                if not isinstance(params, dict):
                    continue
                saved = NumericClampHelper.s_ParseFloat(params.get(SettingsUpgradeV9.KEY_STEP_SIZE))
                if saved is not None:  # an unreadable one is reported by the reader
                    params[SettingsUpgradeV9.KEY_STEP_SIZE] = SettingsUpgradeV9.c_LimitOf(saved)
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_LimitOf(old_step_size: float) -> float:
        """Return the learning rate limit that the old canceller made of its setting."""
        try:
            limit = DspUnitConverter.s_Clamp(
                old_step_size * SettingsUpgradeV9.OLD_STEP_FACTOR,
                SettingsUpgradeV9.OLD_LOWEST_LIMIT,
                SettingsUpgradeV9.OLD_HIGHEST_LIMIT,
            )
            return round(limit, SettingsUpgradeV9.STEP_DIGITS)
        except Exception as exc:
            raise RuntimeError("Failed to convert the step size") from exc
        finally:
            pass
