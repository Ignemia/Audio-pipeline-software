"""High-pass filter canonical telemetry metric key strings."""


class HpfTelemetryKeys:
    """Canonical telemetry custom_metrics keys emitted by HighPassFilterNode."""

    CUTOFF_HZ: str = "cutoff_hz"
    SMOOTHED_CUTOFF_HZ: str = "smoothed_cutoff_hz"
    SLOPE: str = "slope"
    ORDER: str = "order"
    Q_FACTOR: str = "q_factor"
    EFFECTIVE_Q_FACTOR: str = "effective_q_factor"
    GAIN_AT_CUTOFF_DB: str = "gain_at_cutoff_db"
    ATTENUATION_HALF_FC_DB: str = "attenuation_half_fc_db"
    IS_SLOPE_TRANSITIONING: str = "is_slope_transitioning"
