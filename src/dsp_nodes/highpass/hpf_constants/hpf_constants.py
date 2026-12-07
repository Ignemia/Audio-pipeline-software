"""High-pass filter node ranges, defaults and real-time guard constants (plan v2.1 §4.4)."""


class HpfConstants:
    """Ranges, defaults and click-guard timings for HighPassFilterNode."""

    DEFAULT_NAME: str = "High-Pass Filter"
    MIN_CUTOFF_HZ: float = 20.0
    MAX_CUTOFF_HZ: float = 300.0
    DEFAULT_CUTOFF_HZ: float = 85.0
    BASIC_GENTLE_HZ: float = 65.0
    BASIC_STANDARD_HZ: float = 85.0
    BASIC_HEAVY_HZ: float = 110.0
    DEFAULT_SLOPE: str = "18 dB/oct"
    MIN_Q_FACTOR: float = 0.5
    MAX_Q_FACTOR: float = 2.0
    DEFAULT_Q_FACTOR: float = 0.707
    BUTTERWORTH_Q: float = 0.7071067811865475
    PARAM_SMOOTH_TAU_MS: float = 10.0
    RAMP_SUB_BLOCK_SAMPLES: int = 32
    SLOPE_CROSSFADE_MS: float = 20.0
    INITIAL_SCRATCH_CAPACITY: int = 2048
    METRIC_DECIMALS: int = 3

    MSG_INVALID_CUTOFF: str = "cutoff must be a finite number in [20, 300] Hz"
    MSG_INVALID_SLOPE: str = (
        "slope must be one of '6 dB/oct', '12 dB/oct', '18 dB/oct', '24 dB/oct'"
    )
    MSG_INVALID_Q: str = "qFactor must be a finite number in [0.5, 2.0]"
    MSG_UNKNOWN_PRESET: str = "Unknown high-pass preset"
