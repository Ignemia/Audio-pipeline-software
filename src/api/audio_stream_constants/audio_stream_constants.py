"""Buffer sizes, headers, and framing constants for in-browser audio monitoring."""


class AudioStreamConstants:
    """Buffer sizes, headers, and framing constants for in-browser audio monitoring."""

    MONITOR_RING_CAPACITY: int = 32768
    STREAM_CHUNK_FRAMES: int = 256
    CHANNEL_COUNT: int = 1
    SAMPLE_FORMAT: str = "f32le"
    CONTENT_TYPE_PCM: str = "application/octet-stream"
    HEADER_SAMPLE_RATE: str = "X-Audio-Sample-Rate"
    HEADER_CHANNELS: str = "X-Audio-Channels"
    HEADER_FORMAT: str = "X-Audio-Format"
    ROUTE_MONITOR_STREAM: str = "/api/audio/monitor/stream"
    IDLE_POLL_SECONDS: float = 0.002
    BYTES_PER_FLOAT32: int = 4
    CHUNK_TERMINATOR: bytes = b"0\r\n\r\n"
