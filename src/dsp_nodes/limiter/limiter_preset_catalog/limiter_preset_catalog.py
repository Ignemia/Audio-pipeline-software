"""Five True-Peak limiter presets (docs/dsp_research/compressor_and_limiter.md)."""

from typing import ClassVar

from src.common import PresetCatalog
from src.dsp_nodes.limiter.enums import LimiterPresetId, LimiterReactionMode
from src.dsp_nodes.limiter.limiter_constants import LimiterConstants
from src.dsp_nodes.limiter.limiter_param_keys import LimiterParamKeys


class LimiterPresetCatalog(PresetCatalog):
    """Five compliant lookahead True-Peak limiter presets."""

    PRESETS: ClassVar[dict[str, dict[str, object]]] = {
        LimiterPresetId.GAMER_SCREAM.value: {
            LimiterParamKeys.CEILING: LimiterConstants.DEFAULT_CEILING_DB,
            LimiterParamKeys.LOOKAHEAD: LimiterConstants.FAST_LOOKAHEAD_MS,
            LimiterParamKeys.HOLD_MS: LimiterConstants.FAST_HOLD_MS,
            LimiterParamKeys.RELEASE: LimiterConstants.FAST_RELEASE_MS,
            LimiterParamKeys.REACTION_MODE: LimiterReactionMode.FAST.value,
            LimiterParamKeys.TRUE_PEAK: LimiterConstants.DEFAULT_TRUE_PEAK,
            LimiterParamKeys.AUTO_RELEASE: LimiterConstants.DEFAULT_AUTO_RELEASE,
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
            LimiterParamKeys.CEILING: LimiterConstants.DEFAULT_CEILING_DB,
            LimiterParamKeys.LOOKAHEAD: LimiterConstants.SMOOTH_LOOKAHEAD_MS,
            LimiterParamKeys.HOLD_MS: LimiterConstants.SMOOTH_HOLD_MS,
            LimiterParamKeys.RELEASE: LimiterConstants.SMOOTH_RELEASE_MS,
            LimiterParamKeys.REACTION_MODE: LimiterReactionMode.SMOOTH.value,
            LimiterParamKeys.TRUE_PEAK: LimiterConstants.DEFAULT_TRUE_PEAK,
            LimiterParamKeys.AUTO_RELEASE: LimiterConstants.DEFAULT_AUTO_RELEASE,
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
