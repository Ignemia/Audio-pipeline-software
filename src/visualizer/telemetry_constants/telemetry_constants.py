"""Encapsulated ballistics, queue capacity, and timing conversion constants."""

from src.dsp_core import DspBaseConstants


class TelemetryConstants:
    """Encapsulated ballistics, queue capacity, and timing conversion constants."""

    FLOOR_DBFS: float = -120.0
    DECAY_RATE_DB_PER_SEC: float = 60.0
    QUEUE_MAX_PACKETS: int = 32
    EMIT_INTERVAL_MS: float = 16.6
    MAX_WINDOW_NS: int = DspBaseConstants.NS_PER_SEC
    PERCENT_MAX: float = 100.0
    MSG_NO_PACKET: str = "No telemetry packets available yet"

