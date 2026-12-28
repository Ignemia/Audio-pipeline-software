"""Storage naming, ring buffer sizing, and PCM WAV conversion constants."""

from typing import ClassVar

from src.audio.enums import TrackKind


class RecorderConstants:
    """Storage naming, ring buffer sizing, and PCM WAV conversion constants."""

    REC_RING_CAPACITY: int = 32768
    DISK_CHUNK_FRAMES: int = 2048
    WRITER_POLL_SEC: float = 0.01
    WRITER_JOIN_TIMEOUT_SEC: float = 3.0
    MAX_DURATION_SEC: float = 300.0
    RECORDINGS_REL_DIR: str = "recordings"
    WAV_CHANNELS: int = 1
    WAV_SAMPLE_WIDTH_BYTES: int = 2
    INT16_MAX_SCALE: float = 32767.0
    TRACK_SUFFIXES: ClassVar[dict[TrackKind, str]] = {
        TrackKind.RAW_INPUT: "_raw.wav",
        TrackKind.PROCESSED_MONITOR: "_processed.wav",
    }
    META_SUFFIX: str = "_meta.json"
    SAFE_ID_PATTERN: str = r"^[A-Za-z0-9_-]{3,80}$"
    WRITER_THREAD_NAME: str = "SimplyVoiceDualTrackWriter"
    MSG_ALREADY_RECORDING: str = "Recording is already in progress"
    MSG_NOT_RECORDING: str = "No active recording to stop"
    MSG_NOT_FOUND: str = "Recording not found"
    MSG_INVALID_ID: str = "Invalid recording identifier"
    MSG_STARTED: str = "Dual-track A/B recording started"
    MSG_STOPPED: str = "Dual-track A/B recording finalized"
    MSG_DELETED: str = "Recording deleted"
    MSG_WAV_PAIR_OPENED: str = "WAV pair opened"
    MSG_WAV_OPEN_FAILED: str = "Failed to open WAV files: {error}"
    MSG_WAV_PAIR_CLOSED: str = "WAV pair closed"
    MSG_WAV_NO_SAMPLES: str = "No samples to write"
    MSG_WAV_BAD_RATE: str = "Sample rate must be positive"
