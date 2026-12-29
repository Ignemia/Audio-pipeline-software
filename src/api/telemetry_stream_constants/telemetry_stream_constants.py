"""Route, event names, timing and capacity constants of the SSE telemetry stream."""

from http import HTTPStatus

from src.visualizer.telemetry_constants import TelemetryConstants


class TelemetryStreamConstants:
    """Route, event names, timing and capacity constants of the SSE telemetry stream."""

    ROUTE_TELEMETRY_STREAM: str = "/api/telemetry/stream"
    ROUTE_TELEMETRY_STREAM_STATUS: str = "/api/telemetry/stream/status"
    STREAM_RATE_HZ: float = TelemetryConstants.PAGE_RATE_HZ
    MAX_CLIENTS: int = 8
    SLOW_CLIENT_TIMEOUT_S: float = 5.0
    EVENT_NAME: str = "telemetry"
    PACKET_VERSION: int = 1
    KEEPALIVE_COMMENT: str = "ping"
    THREAD_NAME: str = "SimplyVoiceTelemetryStreamPublisher"
    HTTP_OK: int = HTTPStatus.OK
    HTTP_FORBIDDEN: int = HTTPStatus.FORBIDDEN
    HTTP_SERVICE_UNAVAILABLE: int = HTTPStatus.SERVICE_UNAVAILABLE
    MSG_FORBIDDEN: str = "Host or Origin not allowed for streaming endpoints"
    MSG_CAPACITY: str = "Telemetry stream client limit reached"
    MSG_CLOSED: str = "Telemetry stream channel closed"
    MSG_TIMEOUT: str = "No telemetry frame within the keep-alive window"
