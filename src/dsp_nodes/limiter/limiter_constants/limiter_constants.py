"""Calibrated lookahead True-Peak limiter constants and reaction-mode timing profiles.

References:
- docs/dsp_research/compressor_and_limiter.md (§4, §7.4)
- docs/dsp_research/limiter_node_validation.md (§1-§3)
"""

from typing import ClassVar

from src.dsp_core import DspBaseConstants
from src.dsp_nodes.limiter.enums import LimiterReactionMode
from src.dsp_nodes.limiter.limiter_timing import LimiterTiming
from src.dsp_output_controls import SafetyLimiterConstants


class LimiterConstants:
    """Parameter ranges, FAST/SMOOTH macro profiles, and validation messages."""

    DEFAULT_NAME: str = "Peak Limiter"

    MIN_CEILING_DB: float = SafetyLimiterConstants.MIN_CEILING_DB
    MAX_CEILING_DB: float = SafetyLimiterConstants.MAX_CEILING_DB
    DEFAULT_CEILING_DB: float = SafetyLimiterConstants.DEFAULT_CEILING_DB

    MIN_RELEASE_MS: float = SafetyLimiterConstants.MIN_RELEASE_MS
    MAX_RELEASE_MS: float = SafetyLimiterConstants.MAX_RELEASE_MS
    DEFAULT_RELEASE_MS: float = SafetyLimiterConstants.DEFAULT_RELEASE_MS

    MIN_LOOKAHEAD_MS: float = SafetyLimiterConstants.MIN_LOOKAHEAD_MS
    MAX_LOOKAHEAD_MS: float = SafetyLimiterConstants.MAX_LOOKAHEAD_MS
    DEFAULT_LOOKAHEAD_MS: float = SafetyLimiterConstants.DEFAULT_LOOKAHEAD_MS

    MIN_HOLD_MS: float = SafetyLimiterConstants.MIN_HOLD_MS
    MAX_HOLD_MS: float = SafetyLimiterConstants.MAX_HOLD_MS
    DEFAULT_HOLD_MS: float = SafetyLimiterConstants.DEFAULT_HOLD_MS

    DEFAULT_TRUE_PEAK: bool = True
    DEFAULT_AUTO_RELEASE: bool = True

    FAST_RELEASE_MS: float = DEFAULT_RELEASE_MS
    FAST_LOOKAHEAD_MS: float = DEFAULT_LOOKAHEAD_MS
    FAST_HOLD_MS: float = DEFAULT_HOLD_MS
    SMOOTH_RELEASE_MS: float = 75.0
    SMOOTH_LOOKAHEAD_MS: float = 3.0
    SMOOTH_HOLD_MS: float = 1.0

    TIMINGS: ClassVar[dict[LimiterReactionMode, LimiterTiming]] = {
        LimiterReactionMode.FAST: LimiterTiming(FAST_RELEASE_MS, FAST_LOOKAHEAD_MS, FAST_HOLD_MS),
        LimiterReactionMode.SMOOTH: LimiterTiming(
            SMOOTH_RELEASE_MS, SMOOTH_LOOKAHEAD_MS, SMOOTH_HOLD_MS
        ),
    }

    INITIAL_SCRATCH_CAPACITY: int = DspBaseConstants.MAX_BLOCK_SAMPLES

    MSG_INVALID_REACTION_MODE: str = "How fast the volume comes back must be 'fast' or 'smooth'"
    MSG_REACTION_MODE_NOT_SET: str = "The limiter did not take the reaction mode times"

