"""Telemetry keys of the AI denoise node."""


class DenoiseTelemetryKeys:
    """Names published by the running node and read by the panel.

    The app publishes the status fields as PREFIX plus their DenoiseStatusKeys name.
    """

    PREFIX: str = "denoise_"
    HEALTH: str = "denoise_health"
    REDUCTION_DB: str = "denoise_reduction_db"
