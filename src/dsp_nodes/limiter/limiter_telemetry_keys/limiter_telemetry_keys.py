"""Peak limiter canonical telemetry metric key strings."""


class LimiterTelemetryKeys:
    """Canonical telemetry custom_metrics keys emitted by PeakLimiterNode."""

    GAIN_REDUCTION_DB: str = "gain_reduction_db"
    IS_LIMITING: str = "is_limiting"
    CEILING_DBFS: str = "ceiling_dbfs"
    INPUT_TRUE_PEAK_DBTP: str = "input_true_peak_dbtp"
    OUTPUT_TRUE_PEAK_DBTP: str = "output_true_peak_dbtp"
    HEADROOM_DB: str = "headroom_db"
    LATENCY_SAMPLES: str = "latency_samples"
    REACTION_MODE: str = "reaction_mode"
    TRUE_PEAK: str = "true_peak"
    AUTO_RELEASE: str = "auto_release"

