"""Calibrated lookahead True-Peak limiter constants and reaction-mode timing profiles.

References:
- docs/dsp_research/compressor_and_limiter.md (§4, §7.4)
- docs/dsp_research/limiter_node_validation.md (§1-§3)
"""

from src.dsp_output_controls import LevelStageConstants


class LimiterConstants:
    """Parameter ranges, FAST/SMOOTH macro profiles, and validation messages."""

    DEFAULT_NAME: str = "Peak Limiter"

    MIN_CEILING_DB: float = LevelStageConstants.LIMITER_MIN_CEILING_DB
    MAX_CEILING_DB: float = LevelStageConstants.LIMITER_MAX_CEILING_DB
    DEFAULT_CEILING_DB: float = LevelStageConstants.LIMITER_DEFAULT_CEILING_DB

    MIN_RELEASE_MS: float = LevelStageConstants.LIMITER_MIN_RELEASE_MS
    MAX_RELEASE_MS: float = LevelStageConstants.LIMITER_MAX_RELEASE_MS
    DEFAULT_RELEASE_MS: float = LevelStageConstants.LIMITER_DEFAULT_RELEASE_MS

    MIN_LOOKAHEAD_MS: float = LevelStageConstants.LIMITER_MIN_LOOKAHEAD_MS
    MAX_LOOKAHEAD_MS: float = LevelStageConstants.LIMITER_MAX_LOOKAHEAD_MS
    DEFAULT_LOOKAHEAD_MS: float = LevelStageConstants.LIMITER_DEFAULT_LOOKAHEAD_MS

    MIN_HOLD_MS: float = LevelStageConstants.LIMITER_MIN_HOLD_MS
    MAX_HOLD_MS: float = LevelStageConstants.LIMITER_MAX_HOLD_MS
    DEFAULT_HOLD_MS: float = LevelStageConstants.LIMITER_DEFAULT_HOLD_MS

    DEFAULT_TRUE_PEAK: bool = True
    DEFAULT_AUTO_RELEASE: bool = True

    # Reaction-mode macro defaults (FabFilter Pro-L 2 & Signalsmith trade-off)
    FAST_RELEASE_MS: float = 35.0
    FAST_LOOKAHEAD_MS: float = 1.5
    FAST_HOLD_MS: float = 0.5
    SMOOTH_RELEASE_MS: float = 75.0
    SMOOTH_LOOKAHEAD_MS: float = 3.0
    SMOOTH_HOLD_MS: float = 1.0

    INITIAL_SCRATCH_CAPACITY: int = 1024

    MSG_INVALID_REACTION_MODE: str = "reactionMode must be 'fast' or 'smooth'"
    MSG_INVALID_BOOL: str = "Expected a strict boolean flag"
