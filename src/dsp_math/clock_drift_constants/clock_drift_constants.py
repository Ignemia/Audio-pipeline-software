"""Clock-drift DLL, adaptive PI controller, and Smith-Gossett resampler constants."""


class ClockDriftConstants:
    """Verified constants from docs/dsp_research/loopback_clock_sync.md."""

    PHASES: int = 256
    TAPS: int = 16
    # The work buffer of the resampler holds the largest block and this many filter lengths.
    WORK_MIN_TAP_SPANS: int = 4
    RENDER_CHUNK: int = 256  # output samples per pass; sizes the interpolator's work arrays
    KAISER_BETA: float = 8.5
    CUTOFF_RATIO: float = 0.90

    DLL_BANDWIDTH_HZ: float = 0.25
    DLL_MIN_PERIOD_S: float = 1e-4
    DLL_MAX_GAP_MULTIPLIER: float = 3.0
    DLL_MAX_PROGRESS: float = 1.5
    DLL_FALLBACK_PROGRESS: float = 0.5

    PI_INIT_BANDWIDTH_HZ: float = 0.25
    PI_INIT_DURATION_S: float = 3.0
    PI_STEADY_BANDWIDTH_HZ: float = 0.05
    # Fill-level loop: smoothing of the measured fill and length of the fast start.
    FILL_SMOOTH_S: float = 0.2
    FILL_INIT_DURATION_S: float = 2.0
    MAX_DRIFT_RATIO: float = 0.005
    PPM_SCALE: float = 1_000_000.0
    UNITY_RATIO_DEADBAND: float = 1e-7
    PHASE_ALIGN_TOLERANCE: float = 1e-7

    JITTER_GUARD_MS: float = 5.0
    EMERGENCY_HIGH_MULT: int = 8
    EMERGENCY_MIN_SAMPLES: int = 4096
    # A long block that comes late is caught up by the next read, not skipped.
    EMERGENCY_START_LEVELS: float = 1.5

    MSG_INVALID_RATE: str = "Invalid clock-drift resampler sample rate"
    MSG_CONFIGURED: str = "Clock-drift synchronizer configured"
    MSG_NOT_CLEARED: str = "The history of the clock-drift resampler was not cleared"
