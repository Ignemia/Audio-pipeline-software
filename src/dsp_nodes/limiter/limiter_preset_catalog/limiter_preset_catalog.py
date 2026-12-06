"""Calibrated True-Peak limiter preset catalog (5 presets from §7.4)."""

from typing import ClassVar

from src.dsp_nodes.limiter.enums import LimiterPresetId, LimiterReactionMode
from src.dsp_nodes.limiter.limiter_param_keys import LimiterParamKeys


class LimiterPresetCatalog:
    """Five compliant lookahead True-Peak limiter presets."""

    PRESETS: ClassVar[dict[str, dict[str, object]]] = {
        LimiterPresetId.GAMER_SCREAM.value: {
            LimiterParamKeys.CEILING: -1.0,
            LimiterParamKeys.LOOKAHEAD: 1.5,
            LimiterParamKeys.HOLD_MS: 0.5,
            LimiterParamKeys.RELEASE: 35.0,
            LimiterParamKeys.REACTION_MODE: LimiterReactionMode.FAST.value,
            LimiterParamKeys.TRUE_PEAK: True,
            LimiterParamKeys.AUTO_RELEASE: True,
        },
        LimiterPresetId.OPUS_DISCORD_SAFE.value: {
            LimiterParamKeys.CEILING: -1.5,
            LimiterParamKeys.LOOKAHEAD: 1.5,
            LimiterParamKeys.HOLD_MS: 0.75,
            LimiterParamKeys.RELEASE: 40.0,
            LimiterParamKeys.REACTION_MODE: LimiterReactionMode.FAST.value,
            LimiterParamKeys.TRUE_PEAK: True,
            LimiterParamKeys.AUTO_RELEASE: True,
        },
        LimiterPresetId.HEADPHONE_SAFE.value: {
            LimiterParamKeys.CEILING: -3.0,
            LimiterParamKeys.LOOKAHEAD: 2.0,
            LimiterParamKeys.HOLD_MS: 1.0,
            LimiterParamKeys.RELEASE: 50.0,
            LimiterParamKeys.REACTION_MODE: LimiterReactionMode.FAST.value,
            LimiterParamKeys.TRUE_PEAK: True,
            LimiterParamKeys.AUTO_RELEASE: True,
        },
        LimiterPresetId.BROADCAST_MASTER.value: {
            LimiterParamKeys.CEILING: -1.0,
            LimiterParamKeys.LOOKAHEAD: 3.0,
            LimiterParamKeys.HOLD_MS: 1.0,
            LimiterParamKeys.RELEASE: 75.0,
            LimiterParamKeys.REACTION_MODE: LimiterReactionMode.SMOOTH.value,
            LimiterParamKeys.TRUE_PEAK: True,
            LimiterParamKeys.AUTO_RELEASE: True,
        },
        LimiterPresetId.LOUD_MAX.value: {
            LimiterParamKeys.CEILING: -0.3,
            LimiterParamKeys.LOOKAHEAD: 1.0,
            LimiterParamKeys.HOLD_MS: 0.5,
            LimiterParamKeys.RELEASE: 40.0,
            LimiterParamKeys.REACTION_MODE: LimiterReactionMode.FAST.value,
            LimiterParamKeys.TRUE_PEAK: True,
            LimiterParamKeys.AUTO_RELEASE: True,
        },
    }

    @staticmethod
    def s_GetPreset(preset_id: str) -> dict[str, object] | None:
        """Return a shallow copy of the calibrated preset dictionary, or None."""
        try:
            if not isinstance(preset_id, str):
                return None
            found = LimiterPresetCatalog.PRESETS.get(preset_id.strip().lower())
            if found is None:
                return None
            return dict(found)
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_ListPresetIds() -> tuple[str, ...]:
        """Return canonical ordered tuple of supported preset IDs."""
        try:
            return tuple(LimiterPresetCatalog.PRESETS.keys())
        except Exception:
            return ()
        finally:
            pass

