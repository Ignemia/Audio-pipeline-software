"""Peak limiter parameter and telemetry key catalogs."""


class LimiterParamKeys:
    """Canonical parameter keys matching mockup JSON state and schema."""

    CEILING: str = "ceiling"
    RELEASE: str = "release"
    LOOKAHEAD: str = "lookahead"
    HOLD_MS: str = "holdMs"
    REACTION_MODE: str = "reactionMode"
    TRUE_PEAK: str = "truePeak"
    AUTO_RELEASE: str = "autoRelease"

    # Keys owned by the reactionMode preset (timing triple); see limiter_node_validation.md §5.
    TIMING_KEYS: tuple[str, ...] = (RELEASE, LOOKAHEAD, HOLD_MS)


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
