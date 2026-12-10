"""Encapsulated ballistics, queue capacity, and timing conversion constants."""


class TelemetryConstants:
    """Encapsulated ballistics, queue capacity, and timing conversion constants."""

    FLOOR_DBFS: float = -120.0
    DECAY_RATE_DB_PER_SEC: float = 60.0
    QUEUE_MAX_PACKETS: int = 32
    EMIT_INTERVAL_MS: float = 16.6
    NS_PER_US: float = 1000.0
    NS_PER_MS: float = 1_000_000.0
    US_PER_SEC: float = 1_000_000.0
    MAX_WINDOW_NS: int = 1_000_000_000
    PERCENT_MAX: float = 100.0
    PERCENT_MIN: float = 0.0
    ZERO_FLOAT: float = 0.0
    DEFAULT_AUDITION_LABEL: str = "Master Output"
    MSG_NO_PACKET: str = "No telemetry packets available yet"

