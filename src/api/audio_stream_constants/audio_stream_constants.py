"""Route, content type and chunk framing of the browser monitor stream over HTTP."""


class AudioStreamConstants:
    """Route, content type and chunk framing of the browser monitor stream over HTTP."""

    CONTENT_TYPE_PCM: str = "application/octet-stream"
    ROUTE_MONITOR_STREAM: str = "/api/audio/monitor/stream"
    IDLE_POLL_SECONDS: float = 0.002
    CLIENT_CHECK_SECONDS: float = 1.0  # while no audio is written that could fail
    CHUNK_TERMINATOR: bytes = b"0\r\n\r\n"
