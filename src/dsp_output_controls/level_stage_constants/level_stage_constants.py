"""Constants shared by every level stage."""


class LevelStageConstants:
    """Ceiling range, safety limit, and polarity signs."""

    MIN_CAP_DB: float = -36.0
    MAX_CAP_DB: float = 0.0
    DEFAULT_CAP_DB: float = 0.0
    SAFETY_LIMIT: float = 1.0
    PHASE_NORMAL: float = 1.0
    PHASE_INVERTED: float = -1.0
    INITIAL_RAMP_CAPACITY: int = 1024
    DEFAULT_GAIN_DB: float = 0.0
    LIMITER_MIN_CEILING_DB: float = -12.0
    LIMITER_MAX_CEILING_DB: float = 0.0
    LIMITER_DEFAULT_CEILING_DB: float = -1.0
    LIMITER_MIN_RELEASE_MS: float = 10.0
    LIMITER_MAX_RELEASE_MS: float = 500.0
    LIMITER_DEFAULT_RELEASE_MS: float = 35.0
    LIMITER_MIN_LOOKAHEAD_MS: float = 0.5
    LIMITER_MAX_LOOKAHEAD_MS: float = 5.0
    LIMITER_DEFAULT_LOOKAHEAD_MS: float = 1.5
    LIMITER_MIN_HOLD_MS: float = 0.0
    LIMITER_MAX_HOLD_MS: float = 5.0
    LIMITER_DEFAULT_HOLD_MS: float = 0.5
    LIMITER_DEFAULT_SMOOTH_MS: float = 5.0
    LIMITER_MIN_TP_HOLD_SAMPLES: int = 4
    LIMITER_MIN_HOLD_SAMPLES: int = 1
    LIMITER_PDR_SLOW_MULT: float = 5.0
    LIMITER_PDR_SLOW_MIN_MS: float = 100.0
    LIMITER_PDR_SLOW_MAX_MS: float = 500.0
    LIMITER_PDR_CHARGE_RATIO: float = 0.8
    LIMITER_PDR_CHARGE_MIN_MS: float = 35.0
    LIMITER_ACTIVE_GR_THRESHOLD_DB: float = -0.05
    LIMITER_PEAK_CEIL_DB: float = 48.0
    LIMITER_MAX_DELAY_SAMPLES: int = 2048
    LIMITER_GEOMETRY_FADE_MS: float = 1.0
    LIMITER_MIN_GEOMETRY_FADE_MS: float = 0.5
    LIMITER_MSG_INVALID_CEILING: str = "ceiling_db must be finite within [-12.0, 0.0]"
    LIMITER_MSG_INVALID_RELEASE: str = "release_ms must be finite within [10.0, 500.0]"
    LIMITER_MSG_INVALID_LOOKAHEAD: str = "lookahead_ms must be finite within [0.5, 5.0]"
    LIMITER_MSG_INVALID_HOLD: str = "hold_ms must be finite within [0.0, 5.0]"
