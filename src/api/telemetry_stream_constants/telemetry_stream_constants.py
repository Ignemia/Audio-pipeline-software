"""Route, event names, timing and capacity constants of the SSE telemetry stream."""


class TelemetryStreamConstants:
    """Route, event names, timing and capacity constants of the SSE telemetry stream."""

    ROUTE_TELEMETRY_STREAM: str = "/api/telemetry/stream"
    ROUTE_TELEMETRY_STREAM_STATUS: str = "/api/telemetry/stream/status"
    STREAM_RATE_HZ: float = 30.0
    CHANNEL_CAPACITY: int = 2
    MAX_CLIENTS: int = 8
    RETRY_MS: int = 1000
    KEEPALIVE_S: float = 15.0
    SLOW_CLIENT_TIMEOUT_S: float = 5.0
    EVENT_NAME: str = "telemetry"
    PACKET_VERSION: int = 1
    CONTENT_TYPE: str = "text/event-stream; charset=utf-8"
    KEEPALIVE_COMMENT: str = "ping"
    THREAD_NAME: str = "ResonantTelemetryStreamPublisher"
    STOP_JOIN_TIMEOUT_S: float = 1.0
    HTTP_OK: int = 200
    HTTP_FORBIDDEN: int = 403
    HTTP_SERVICE_UNAVAILABLE: int = 503
    MSG_FORBIDDEN: str = "Host or Origin not allowed for streaming endpoints"
    MSG_CAPACITY: str = "Telemetry stream client limit reached"
    MSG_CLOSED: str = "Telemetry stream channel closed"
    MSG_TIMEOUT: str = "No telemetry frame within the keep-alive window"
