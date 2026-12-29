"""Values that every SSE stream has in common."""


class SseStreamConstants:
    """Content type, timing and capacity that every SSE stream has in common."""

    CONTENT_TYPE: str = "text/event-stream; charset=utf-8"
    RETRY_MS: int = 1000
    KEEPALIVE_S: float = 15.0
    CHANNEL_CAPACITY: int = 2
    STOP_JOIN_TIMEOUT_S: float = 1.0
    DRAIN_POLL_S: float = 0.005
    MAX_CLIENTS: int = 8
    SLOW_CLIENT_TIMEOUT_S: float = 5.0
    KEEPALIVE_COMMENT: str = "ping"
    MSG_CAPACITY: str = "Stream client limit reached"
    MSG_CLOSED: str = "Stream channel closed"
    MSG_TIMEOUT: str = "No frame within the keep-alive window"
