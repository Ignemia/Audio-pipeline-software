"""Server-side hardware output stream sizing, state names and messages (Task 21-002A)."""


class MasterOutputConstants:
    """Server-side hardware output stream sizing, state names and messages."""

    OUTPUT_CHANNELS: int = 2
    MONO_CHANNELS: int = 1
    TARGET_FILL_MS: float = 20.0
    HOST_PERIOD_FRAMES: int = 0
    EMERGENCY_MIN_FRAMES: int = 4096
    EMERGENCY_PUSH_FACTOR: int = 8
    STOPPED_CONFIRM_CHECKS: int = 2
    READ_SEQ_ATTEMPTS: int = 3
    RING_CAPACITY: int = 16384
    RING_BLOCK_MULTIPLIER: int = 4
    CALLBACK_SCRATCH_FRAMES: int = 8192
    OUT_SCRATCH_MARGIN: int = 64
    PUSH_CHUNK_FRAMES: int = 256
    LATENCY_HINT: str = "low"
    STATE_NONE: str = "none"
    STATE_STREAMING: str = "streaming"
    STATE_MISSING: str = "missing"
    STATE_ERROR: str = "error"
    MSG_OPENED: str = "Hardware output stream opened"
    MSG_CLOSED: str = "Hardware output stream closed"
    MSG_NOT_OPEN: str = "Output streams are not supported by this stream factory"
    MSG_STREAM_STOPPED: str = (
        "The device stopped the stream (unplugged, disabled or in exclusive use by another app)"
    )
    MSG_RECORDING_DEVICE: str = (
        "This is a recording device. Windows does not let applications play audio into it, "
        "so nothing is sent. Pick the playback side of the cable instead."
    )
