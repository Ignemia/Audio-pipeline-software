"""Telemetry JSON keys."""


class TelemetryKeys:
    """Encapsulated string identifiers for telemetry serialization."""

    NODE_ID: str = "node_id"
    EXECUTION_TIME_US: str = "execution_time_us"
    PEAK_DBFS: str = "peak_dbfs"
    RMS_DBFS: str = "rms_dbfs"
    IS_BYPASSED: str = "is_bypassed"
    CUSTOM_METRICS: str = "custom_metrics"
