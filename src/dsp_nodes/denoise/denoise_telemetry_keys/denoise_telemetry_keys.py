"""Telemetry keys of the AI denoise node."""


class DenoiseTelemetryKeys:
    """Names published by the running node and read by the panel."""

    PREFIX: str = "denoise_"
    ENGINE: str = "denoise_engine"
    DEVICE: str = "denoise_device"
    HEALTH: str = "denoise_health"
    INFER_MS: str = "denoise_infer_ms"
    INFER_P99_MS: str = "denoise_infer_p99_ms"
    LATE_PERCENT: str = "denoise_late_percent"
    LATENCY_MS: str = "denoise_latency_ms"
    REDUCTION_DB: str = "denoise_reduction_db"
