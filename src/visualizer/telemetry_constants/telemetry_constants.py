"""Encapsulated ballistics, queue capacity, and timing conversion constants."""

from src.dsp_core import DspLog, TimeUnitConstants


class TelemetryConstants:
    """Encapsulated ballistics, queue capacity, and timing conversion constants."""

    DECAY_RATE_DB_PER_SEC: float = 60.0
    PAGE_RATE_HZ: float = 30.0  # how often the page's telemetry stream reads the newest packet
    # Two packets per read: a reader that drifts against the audio blocks still finds a new one.
    PACKETS_PER_READ: int = 2
    EMIT_INTERVAL_MS: float = TimeUnitConstants.MS_PER_SEC / (PAGE_RATE_HZ * PACKETS_PER_READ)
    MAX_WINDOW_NS: int = TimeUnitConstants.NS_PER_SEC
    PERCENT_MAX: float = 100.0
    LOG_SLOT: int = DspLog.s_RegisterComponent("telemetry")  # real-time failure events
    ROUND_DIGITS: int = 2  # decimals of the times and levels in a packet
    MSG_NO_PACKET: str = "No telemetry packets available yet"
    MSG_READ_FAILED: str = "Failed reading telemetry packet: {reason}"

