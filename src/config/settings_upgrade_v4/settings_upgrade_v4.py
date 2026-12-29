"""Upgrades settings of schema 4 to 5."""

from typing import ClassVar

from src.common import JsonNumber
from src.config.i_settings_upgrade_step import ISettingsUpgradeStep
from src.config.numeric_clamp_helper import NumericClampHelper
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_upgrade_helper import SettingsUpgradeHelper
from src.dsp_core import NodeIds


class SettingsUpgradeV4(ISettingsUpgradeStep):
    """The parameters of the former denoise engines are replaced."""

    OLD_OFF_MODEL: str = "Off"
    # Written down here: a later change of the denoise node must not change what this step does.
    KEY_MODEL: str = "model"
    KEY_LIMIT: str = "limit"
    KEY_PRESET: str = "preset"
    NEW_PARAMS: ClassVar[dict[str, object]] = {
        "model": "auto",
        "limit": 28.0,
        "preset": "balanced",
        "failPolicy": "dry",
        "stabilityMs": 20.0,  # new in schema 5, so nobody has chosen another value (KD-073)
        "device": "auto",
        "gpuPriority": "auto",
    }
    MIN_LIMIT_DB: float = 6.0
    MAX_LIMIT_DB: float = 60.0
    PRESET_LIMITS_DB: ClassVar[dict[str, float]] = {
        "natural": 12.0,
        "balanced": 28.0,
        "strong": 42.0,
        "maximum": 60.0,
    }
    PRESET_TOLERANCE_DB: float = 0.5
    NO_PRESET: str = "custom"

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
            step = SettingsUpgradeV4
            for entry in SettingsUpgradeHelper.s_NodeEntries(raw_nodes, NodeIds.DENOISE):
                old = entry.get(SettingsJsonKeys.PARAMS)
                old = old if isinstance(old, dict) else {}
                params = dict(step.NEW_PARAMS)
                if old.get(step.KEY_MODEL) == step.OLD_OFF_MODEL:
                    entry[SettingsJsonKeys.ENABLED] = False
                limit = JsonNumber.s_Float(old.get(step.KEY_LIMIT))
                if limit is not None:
                    clamped = NumericClampHelper.s_ClampFloat(
                        limit, step.MIN_LIMIT_DB, step.MAX_LIMIT_DB
                    )
                    params[step.KEY_LIMIT] = clamped
                    params[step.KEY_PRESET] = step.c_MatchPreset(clamped)
                entry[SettingsJsonKeys.PARAMS] = params
            return True
        except Exception as exc:
            raise RuntimeError("Failed to upgrade the denoise parameters") from exc
        finally:
            pass

    @staticmethod
    def c_MatchPreset(limit_db: float) -> str:
        """Return the preset with this limit, or custom."""
        try:
            for preset, preset_limit in SettingsUpgradeV4.PRESET_LIMITS_DB.items():
                if abs(preset_limit - limit_db) <= SettingsUpgradeV4.PRESET_TOLERANCE_DB:
                    return preset
            return SettingsUpgradeV4.NO_PRESET
        except Exception as exc:
            raise RuntimeError("Failed to match a denoise preset") from exc
        finally:
            pass
