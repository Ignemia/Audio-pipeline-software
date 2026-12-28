"""Constants shared by every level stage."""

from src.dsp_core import DspBaseConstants


class LevelStageConstants:
    """Ceiling range, safety limit, and polarity signs."""

    MIN_CAP_DB: float = -36.0
    MAX_CAP_DB: float = 0.0
    DEFAULT_CAP_DB: float = 0.0
    SAFETY_LIMIT: float = 1.0
    PHASE_NORMAL: float = 1.0
    PHASE_INVERTED: float = -1.0
    INITIAL_RAMP_CAPACITY: int = DspBaseConstants.MAX_BLOCK_SAMPLES
    DEFAULT_GAIN_DB: float = 0.0
    MSG_APPLY_FAILED: str = "The level stage could not apply the value"
    MSG_INVALID_SMOOTH: str = "smooth_ms must be a finite number within the allowed range"
