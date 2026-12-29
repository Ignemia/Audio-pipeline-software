"""Ring, chunk and sample format values of the browser monitor stream."""


class BrowserStreamConstants:
    """Ring, chunk and sample format values of the browser monitor stream."""

    MONITOR_RING_CAPACITY: int = 32768
    STREAM_CHUNK_FRAMES: int = 256
    MIN_CHUNK_FRAMES: int = 64
    CHANNEL_COUNT: int = 1
    SAMPLE_FORMAT: str = "f32le"
    HEADER_SAMPLE_RATE: str = "X-Audio-Sample-Rate"
    HEADER_CHANNELS: str = "X-Audio-Channels"
    HEADER_FORMAT: str = "X-Audio-Format"
