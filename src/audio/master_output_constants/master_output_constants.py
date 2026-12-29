"""Server-side hardware output stream sizing and messages (Task 21-002A)."""

from src.dsp_core import DspBaseConstants


class MasterOutputConstants:
    """Server-side hardware output stream sizing and messages."""

    OUTPUT_CHANNELS: int = 2
    MONO_CHANNELS: int = 1
    TARGET_FILL_MS: float = 40.0  # reserve for late blocks; all of it is delay
    CUT_FADE_MS: float = 5.0  # blend where the played sound breaks off, begins or jumps
    HOST_PERIOD_FRAMES: int = 0
    EMERGENCY_MIN_FRAMES: int = 4096
    EMERGENCY_PUSH_FACTOR: int = 8
    STOPPED_CONFIRM_CHECKS: int = 2
    READ_SEQ_ATTEMPTS: int = 3
    RING_CAPACITY: int = 16384
    CALLBACK_SCRATCH_FRAMES: int = DspBaseConstants.MAX_BLOCK_SAMPLES
    OUT_SCRATCH_MARGIN: int = 64
    PUSH_CHUNK_FRAMES: int = 256
    WASAPI_LATENCY_S: float = 0.05  # Windows device buffer; "low" gives 20 ms, all of it is delay
    LATENCY_HINT: str = "low"  # every other sound system
    MSG_OPENED: str = "Hardware output stream opened"
    MSG_CLOSED: str = "Hardware output stream closed"
    MSG_OPEN_FAILED: str = "Failed to open hardware output stream: {error}"
    MSG_NOT_CLOSED: str = "The output could not be closed cleanly"
    MSG_NOT_STARTED: str = "Output stream failed to start"
    MSG_ERROR: str = "Output stream error"
    MSG_PERIOD_TOO_LONG: str = "The device asks for more samples at once than the app can hand over"
    MSG_DEVICE_NOT_FOUND: str = "Device '{name}' not found"
    MSG_DEVICES_UNREADABLE: str = "{problem}. The app tries again by itself"
    MSG_STREAM_STOPPED: str = (
        "The device stopped the stream (unplugged, disabled or in exclusive use by another app)"
    )
    MSG_RECORDING_DEVICE: str = (
        "This is a recording device. Windows does not let applications play audio into it, "
        "so nothing is sent. Pick the playback side of the cable instead."
    )
