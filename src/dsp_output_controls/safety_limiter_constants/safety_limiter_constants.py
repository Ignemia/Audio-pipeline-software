"""Constants of the SafetyLimiter and the parts it is built from."""

from src.dsp_math import DspPrimitiveConstants


class SafetyLimiterConstants:
    """Ranges, defaults, release timing, geometry fade and error texts of the limiter."""

    MIN_CEILING_DB: float = -12.0
    MAX_CEILING_DB: float = 0.0
    DEFAULT_CEILING_DB: float = -1.0
    MIN_RELEASE_MS: float = 10.0
    MAX_RELEASE_MS: float = 500.0
    DEFAULT_RELEASE_MS: float = 35.0
    MIN_LOOKAHEAD_MS: float = 0.5
    MAX_LOOKAHEAD_MS: float = 5.0
    DEFAULT_LOOKAHEAD_MS: float = 1.5
    MIN_HOLD_MS: float = 0.0
    MAX_HOLD_MS: float = 5.0
    DEFAULT_HOLD_MS: float = 0.5
    DEFAULT_SMOOTH_MS: float = 5.0
    MIN_TP_HOLD_SAMPLES: int = 4
    MIN_HOLD_SAMPLES: int = 1
    PDR_SLOW_MULT: float = 5.0
    PDR_SLOW_MIN_MS: float = 100.0
    PDR_SLOW_MAX_MS: float = 500.0
    PDR_CHARGE_RATIO: float = 0.8
    PDR_CHARGE_MIN_MS: float = 35.0
    ACTIVE_GR_THRESHOLD_DB: float = -0.05
    PEAK_CEIL_DB: float = 800.0  # above any float32 sample: a measured peak is never cut
    MAX_DELAY_SAMPLES: int = 2048
    GEOMETRY_FADE_MS: float = 5.0
    MSG_APPLY_FAILED: str = "The limiter could not apply the value"
    MSG_CONFIGURE_REFUSED: str = "The limiter refused the sample rate"
    MSG_INVALID_CEILING: str = (
        f"ceiling must be finite within [{MIN_CEILING_DB}, {MAX_CEILING_DB}]"
    )
    MSG_INVALID_RELEASE: str = (
        f"release must be finite within [{MIN_RELEASE_MS}, {MAX_RELEASE_MS}]"
    )
    MSG_INVALID_LOOKAHEAD: str = (
        f"lookahead must be finite within [{MIN_LOOKAHEAD_MS}, {MAX_LOOKAHEAD_MS}]"
    )
    MSG_INVALID_TRUE_PEAK: str = DspPrimitiveConstants.MSG_INVALID_PARAM_BOOL.format(
        name="truePeak"
    )
    MSG_INVALID_AUTO_RELEASE: str = DspPrimitiveConstants.MSG_INVALID_PARAM_BOOL.format(
        name="autoRelease"
    )
    MSG_INVALID_HOLD: str = f"holdMs must be finite within [{MIN_HOLD_MS}, {MAX_HOLD_MS}]"
