"""Route, event names, timing and capacity constants of the SSE telemetry stream."""

from src.visualizer.telemetry_constants import TelemetryConstants


class TelemetryStreamConstants:
    """Route, event names, timing and capacity constants of the SSE telemetry stream."""

    ROUTE_TELEMETRY_STREAM: str = "/api/telemetry/stream"
    ROUTE_TELEMETRY_STREAM_STATUS: str = "/api/telemetry/stream/status"
    STREAM_RATE_HZ: float = TelemetryConstants.PAGE_RATE_HZ
    MAX_CLIENTS: int = 8
    EVENT_NAME: str = "telemetry"
    PACKET_VERSION: int = 1
    THREAD_NAME: str = "SimplyVoiceTelemetryStreamPublisher"
    MSG_CAPACITY: str = "Telemetry stream client limit reached"
    MSG_NOT_MEASURED: str = "The live values could not be read"
    MSG_NOT_SERIALIZED: str = "The live values could not be put into a message"
    MSG_UNAVAILABLE: str = "Telemetry stream unavailable"
    MSG_STATUS: str = "Telemetry stream status"
