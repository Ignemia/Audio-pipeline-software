"""Values that every SSE stream has in common."""


class SseStreamConstants:
    """Content type, timing and capacity that every SSE stream has in common."""

    CONTENT_TYPE: str = "text/event-stream; charset=utf-8"
    RETRY_MS: int = 1000
    KEEPALIVE_S: float = 15.0
    CHANNEL_CAPACITY: int = 2
    STOP_JOIN_TIMEOUT_S: float = 1.0
    DRAIN_POLL_S: float = 0.005
