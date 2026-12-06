"""Canonical telemetry metric key strings published by I/O nodes."""


class IoNodeTelemetryKeys:
    """Canonical telemetry custom_metrics keys published by I/O nodes."""

    TRIM_DB: str = "trim_db"
    DC_BLOCK: str = "dc_block"
    PHASE_INVERT: str = "phase_invert"
    GAIN_SMOOTH_MS: str = "gain_smooth_ms"
    DC_OFFSET_EST: str = "dc_offset_est"
    GAIN_DB: str = "gain_db"
    OUTPUT_CAP_DBFS: str = "output_cap_dbfs"
    CLIPPED_SAMPLES: str = "clipped_samples"
    IS_CLIPPING: str = "is_clipping"
    CAP_ENGAGED: str = "cap_engaged"
    HEADROOM_DB: str = "headroom_db"

