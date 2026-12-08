"""Server-side hardware output stream sizing, state names and status keys (Task 21-002A)."""


class MasterOutputConstants:
    """Server-side hardware output stream sizing, state names and status keys."""

    OUTPUT_CHANNELS: int = 2
    MONO_CHANNELS: int = 1
    TARGET_FILL_MS: float = 20.0
    RING_CAPACITY: int = 16384
    CALLBACK_SCRATCH_FRAMES: int = 8192
    OUT_SCRATCH_MARGIN: int = 64
    WASAPI_HOST_TOKEN: str = "WASAPI"
    LATENCY_HINT: str = "low"
    STATE_NONE: str = "none"
    STATE_STREAMING: str = "streaming"
    STATE_MISSING: str = "missing"
    STATE_ERROR: str = "error"
    KEY_DEVICE: str = "device"
    KEY_DEVICE_INDEX: str = "device_index"
    KEY_STATE: str = "state"
    KEY_MESSAGE: str = "message"
    KEY_CHANNELS: str = "channels"
    KEY_DRIFT_PPM: str = "drift_ppm"
    KEY_FILL_MS: str = "fill_ms"
    KEY_UNDERRUNS: str = "underruns"
    KEY_OVERRUNS: str = "overruns"
    KEY_MASTER: str = "master"
    KEY_MONITOR: str = "monitor"
    MSG_OPENED: str = "Hardware output stream opened"
    MSG_CLOSED: str = "Hardware output stream closed"
    MSG_NOT_OPEN: str = "Output streams are not supported by this stream factory"
    MSG_BUSY: str = "Hardware output stream is reconfiguring"
