"""Route, event name, packet keys, rate and messages of the SSE spectrum stream."""


class SpectrumStreamConstants:
    """Route, event name, packet keys, rate and messages of the SSE spectrum stream.

    Capacity, timing and HTTP values are shared with TelemetryStreamConstants.
    """

    ROUTE_SPECTRUM_STREAM: str = "/api/spectrum/stream"
    EVENT_NAME: str = "spectrum"
    PACKET_VERSION: int = 1
    STREAM_RATE_HZ: float = 30.0
    LEVEL_DECIMALS: int = 1
    KEY_V: str = "v"
    KEY_SEQ: str = "seq"
    KEY_ACTIVE: str = "active"
    KEY_FREQS_HZ: str = "freqs_hz"
    KEY_BEFORE_DB: str = "before_db"
    KEY_AFTER_DB: str = "after_db"
    THREAD_NAME: str = "ResonantSpectrumStreamPublisher"
    NAME: str = "Spectrum stream"
    MSG_CAPACITY: str = "Spectrum stream client limit reached"
    MSG_STOPPED: str = "Spectrum stream is stopped"
    MSG_BUSY: str = "Spectrum stream publisher is still stopping"
    MSG_SOURCE_FAILED: str = "Spectrum analyzer could not be started"
    MSG_NOT_MEASURED: str = "Spectrum picture could not be computed"
    MSG_NOT_SERIALIZED: str = "Spectrum picture could not be sent"
