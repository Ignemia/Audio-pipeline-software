"""Canonical telemetry metric key strings published by I/O nodes."""


class IoNodeTelemetryKeys:
    """Canonical telemetry custom_metrics keys published by I/O nodes."""

    DC_OFFSET_EST: str = "dc_offset_est"
    CLIPPED_SAMPLES: str = "clipped_samples"
    IS_CLIPPING: str = "is_clipping"
    CAP_ENGAGED: str = "cap_engaged"
    HEADROOM_DB: str = "headroom_db"

