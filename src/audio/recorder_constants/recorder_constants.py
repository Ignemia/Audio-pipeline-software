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
    MAX_TRACK_DELAY_SEC: float = 1.0  # more delay of the filters than this is not evened out
    RECORDINGS_REL_DIR: str = "recordings"
    WAV_CHANNELS: int = 1
    WAV_SAMPLE_WIDTH_BYTES: int = 2
    TRACK_SUFFIXES: ClassVar[dict[TrackKind, str]] = {
        TrackKind.RAW_INPUT: "_raw.wav",
        TrackKind.PROCESSED_MONITOR: "_processed.wav",
    }
    META_SUFFIX: str = "_meta.json"
    ID_CHARS: str = "A-Za-z0-9_-"  # regex class body: what a recording id may hold
    SAFE_ID_PATTERN: str = rf"^[{ID_CHARS}]{{3,80}}$"
    UNSAFE_ID_RUN_PATTERN: str = rf"[^{ID_CHARS}]+"
    ID_PREFIX: str = "rec_"
    ID_TIME_FORMAT: str = "%Y%m%d_%H%M%S_%f"
    ID_TIME_CUT_DIGITS: int = 3  # microseconds cut down to milliseconds
    ID_DEFAULT_TAG: str = "master"
    ID_TAG_MAX_CHARS: int = 24
    WRITER_THREAD_NAME: str = "SimplyVoiceDualTrackWriter"
    FULL_TAKE_THREAD_NAME: str = "SimplyVoiceFullTakeEnd"
    NOTICE_RATE_CHANGED: str = (
        "It ends where the sample rate was changed; start a new recording for the new rate."
    )
    NOTICE_MIC_LOST: str = (
        "It ends where the microphone stopped: it was lost, or the device list was refreshed."
    )
    NOTICE_MIC_CHANGED: str = (
        "It ends where the microphone was restarted, because its settings were changed."
    )
    NOTICE_LONGEST_TAKE: str = (
        f"It ends after {MAX_DURATION_SEC / 60:.0f} minutes, the longest a recording can be."
    )
    NOTICE_SAMPLES_LOST: str = (
        "The disk was too slow: {lost_ms} ms of sound are missing, so the recording has jumps."
    )
    NOTICE_NOT_WRITTEN: str = "{lost_ms} ms of sound could not be written; is the disk full?"
    NOTICE_BLOCKS_FAILED: str = (
        "An error in the app damaged {lost_ms} ms of sound, which are missing or silent."
    )
    NOTICE_WRITE_FAILED: str = "It ends where the disk took no more sound."
    NOTICE_TOO_SHORT: str = (
        "It holds no sound, because it is shorter than the filters hold the voice back."
    )
    NOTICE_INTERRUPTED: str = (
        "The app was closed before this recording was described; which filters and settings it "
        "used is unknown."
    )
    NOTICE_NOT_DESCRIBED: str = (
        "Its description could not be saved: once the app restarts, the filters and settings it "
        "used are unknown."
    )
    MSG_ALREADY_RECORDING: str = "Recording is already in progress"
    MSG_STILL_SAVING: str = (
        "The disk is still busy with the last recording; start again when that is saved"
    )
    MSG_SAVED_LATER: str = (
        "The disk does not answer; the recording is saved, and listed in Compare, once it does"
    )
    MSG_NOT_RECORDING: str = "Nothing is being recorded"
    MSG_NOT_FOUND: str = "This recording does not exist any more"
    MSG_TRACK_NOT_FOUND: str = "This recording has no such track"
    MSG_INVALID_ID: str = "This recording does not exist"
    MSG_STARTED: str = "The recording has started"
    MSG_STOPPED: str = "The recording is saved"
    MSG_MANIFEST_NOT_SAVED: str = (
        "The recording is on disk and listed, but its description could not be saved"
    )
    MSG_MANIFEST_UNREADABLE: str = "The description of a recording cannot be read; it is not listed"
    MSG_NOT_AN_OBJECT: str = "not a JSON object"
    MSG_LIST_FAILED: str = "The recordings could not be listed"
    MSG_RESTORE_FAILED: str = "Interrupted recordings could not be looked for"
    MSG_START_FAILED: str = "The recording could not be started"
    MSG_STOP_FAILED: str = "The recording could not be finished"
    MSG_WRITER_ENDED: str = "The recording stopped writing to the disk"
    MSG_DELETED: str = "Recording deleted"
    MSG_WAV_PAIR_OPENED: str = "WAV pair opened"
    MSG_WAV_OPEN_FAILED: str = (
        "The sound files could not be created. Check the free space on the disk"
    )
    MSG_WAV_PAIR_CLOSED: str = "WAV pair closed"
    MSG_WAV_CLOSE_FAILED: str = "The sound files could not be finished: {error}"
    MSG_WAV_NO_SAMPLES: str = "No samples to write"
    MSG_WAV_BAD_RATE: str = "Sample rate must be positive"
