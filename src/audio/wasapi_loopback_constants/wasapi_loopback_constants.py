"""Core Audio COM CLSIDs/IIDs, flags, WAVEFORMAT constants, and timing bounds."""

from typing import ClassVar

from src.dsp_core import DspBaseConstants


class WasapiLoopbackConstants:
    """Core Audio COM identifiers, vtable slot indices, status keys, and timing constants."""

    CLSID_MM_DEVICE_ENUMERATOR: str = "{BCDE0395-E52F-467C-8E3D-C4579291692E}"
    IID_IMM_DEVICE_ENUMERATOR: str = "{A95664D2-9614-4F35-A746-DE8DB63617E6}"
    IID_IAUDIO_CLIENT: str = "{1CB9AD4C-DBFA-4C32-B178-C2F568A703B2}"
    IID_IAUDIO_CAPTURE_CLIENT: str = "{C8ADBD64-E71E-48A0-A4DE-185C395CD317}"
    IID_IAUDIO_RENDER_CLIENT: str = "{F294ACFC-3146-4483-A7BF-ADDCA7C260E2}"
    PKEY_FRIENDLY_NAME_GUID: str = "{A45C254E-DF1C-4EFD-8020-67D146A850E0}"
    PKEY_FRIENDLY_NAME_PID: int = 14
    SUBTYPE_IEEE_FLOAT: str = "00000003-0000-0010-8000-00aa00389b71"
    SUBTYPE_PCM: str = "00000001-0000-0010-8000-00aa00389b71"

    CLSCTX_ALL: int = 0x17
    E_DATA_FLOW_RENDER: int = 0
    E_ROLE_CONSOLE: int = 0
    DEVICE_STATE_ACTIVE: int = 1
    STGM_READ: int = 0
    AUDCLNT_SHAREMODE_SHARED: int = 0
    AUDCLNT_STREAMFLAGS_LOOPBACK: int = 0x00020000
    AUDCLNT_STREAMFLAGS_EVENTCALLBACK: int = 0x00040000
    AUDCLNT_BUFFERFLAGS_DATA_DISCONTINUITY: int = 0x1
    AUDCLNT_BUFFERFLAGS_SILENT: int = 0x2
    AUDCLNT_BUFFERFLAGS_TIMESTAMP_ERROR: int = 0x4
    BUFFER_DURATION_HNS: int = 200_000
    SILENT_KEEPER_BUFFER_HNS: int = 400_000
    EVENT_WAIT_TIMEOUT_MS: int = 20
    WAIT_OBJECT_0: int = 0
    DEFAULT_PERIOD_MS: float = 10.0
    MIN_PERIOD_FRAMES: int = 16
    HNS_PER_SEC: float = 10_000_000.0
    HNS_TO_NS: int = 100
    NS_TO_SEC: float = 1e-9
    QPC_REANCHOR_DRIFT_S: float = 0.050
    SRC_SCRATCH_INIT_CAPACITY: int = 2048
    VT_LPWSTR: int = 31

    WAVE_FORMAT_PCM: int = 1
    WAVE_FORMAT_IEEE_FLOAT: int = 3
    WAVE_FORMAT_EXTENSIBLE: int = 0xFFFE
    BITS_16: int = 16
    BITS_24: int = 24
    BITS_32: int = 32
    SCALE_INT16: float = 1.0 / 32768.0
    SCALE_INT24: float = 1.0 / 8388608.0
    SCALE_INT32: float = 1.0 / 2147483648.0

    DEFAULT_ENDPOINT_ID: str = DspBaseConstants.DEFAULT_SPEAKER_ID
    DEFAULT_FRIENDLY_NAME: str = "OS Default Speaker Output"
    FALLBACK_CHANNELS: int = 2
    RING_CAPACITY: int = 65536
    MAX_PACKET_FRAMES: int = 1920
    MIN_BLOCK_SIZE: int = 32
    DEFAULT_BLOCK_ALIGN: int = 8
    STEREO_HALF: float = 0.5
    TARGET_FILL_BLOCKS: int = 2
    MAX_FILL_BLOCKS: int = 4
    SIGNAL_PEAK_THRESHOLD: float = 1e-4
    CHANNEL_ACTIVE_RMS: float = 1e-6
    MIN_DOWNMIX_CLIP: float = -1.0
    MAX_DOWNMIX_CLIP: float = 1.0
    ITU_DOWNMIX_6CH: ClassVar[tuple[float, ...]] = (0.5, 0.5, 0.35, 0.0, 0.25, 0.25)
    ITU_DOWNMIX_8CH: ClassVar[tuple[float, ...]] = (
        0.5,
        0.5,
        0.35,
        0.0,
        0.25,
        0.25,
        0.25,
        0.25,
    )
    CAPTURE_POLL_SLEEP_S: float = 0.002
    STOP_JOIN_TIMEOUT_S: float = 1.5
    READ_ERROR_LIMIT: int = 3  # failed reads in a row before the capture counts as lost
    REOPEN_WAIT_FIRST_S: float = 0.5
    REOPEN_WAIT_MAX_S: float = 5.0
    REOPEN_WAIT_GROWTH: float = 2.0
    DEFAULT_CHECK_INTERVAL_S: float = 5.0  # one check takes Windows about 6 ms
    THREAD_NAME: str = "SimplyVoiceWasapiLoopbackThread"

    SLOT_ENUM_ENDPOINTS: int = 3
    SLOT_GET_DEFAULT_ENDPOINT: int = 4
    SLOT_GET_DEVICE: int = 5
    SLOT_COLL_GET_COUNT: int = 3
    SLOT_COLL_ITEM: int = 4
    SLOT_DEV_ACTIVATE: int = 3
    SLOT_DEV_OPEN_PROPS: int = 4
    SLOT_DEV_GET_ID: int = 5
    SLOT_PROP_GET_VALUE: int = 5
    SLOT_AC_INITIALIZE: int = 3
    SLOT_AC_GET_BUFFER_SIZE: int = 4
    SLOT_AC_GET_CURRENT_PADDING: int = 6
    SLOT_AC_GET_MIX_FORMAT: int = 8
    SLOT_AC_GET_DEVICE_PERIOD: int = 9
    SLOT_AC_START: int = 10
    SLOT_AC_STOP: int = 11
    SLOT_AC_SET_EVENT_HANDLE: int = 13
    SLOT_AC_GET_SERVICE: int = 14
    SLOT_ACC_GET_BUFFER: int = 3
    SLOT_ACC_RELEASE_BUFFER: int = 4
    SLOT_ACC_GET_NEXT_PACKET: int = 5
    SLOT_ARC_GET_BUFFER: int = 3
    SLOT_ARC_RELEASE_BUFFER: int = 4

    KEY_ID: str = "endpoint_id"
    KEY_NAME: str = "name"
    KEY_SAMPLE_RATE: str = "sample_rate"
    KEY_CHANNELS: str = "channels"
    KEY_IS_DEFAULT: str = "is_default"
    KEY_ENABLED: str = "enabled"
    KEY_STATE: str = "state"
    KEY_HAS_SIGNAL: str = "has_signal"
    KEY_LEVEL_DBFS: str = "level_dbfs"
    KEY_DRIFT_PPM: str = "drift_ppm"
    KEY_FILL_MS: str = "fill_ms"
    KEY_TARGET_FILL_MS: str = "target_fill_ms"
    KEY_UNDERRUN_COUNT: str = "underrun_count"
    KEY_HARD_SKIP_COUNT: str = "hard_skip_count"
    KEY_DISCONTINUITY_COUNT: str = "discontinuity_count"
    KEY_EVENT_DRIVEN: str = "event_driven"
    KEY_SILENT_KEEPER_ACTIVE: str = "silent_keeper_active"
    KEY_PRIMED: str = "primed"
    MSG_LOOPBACK_UPDATED: str = "Loopback reference target updated"
    MSG_LOOPBACK_OPENED: str = "WASAPI loopback opened"
    MSG_SILENT_KEEPER_STARTED: str = "WASAPI silent render keeper active"
    MSG_SILENT_KEEPER_UNAVAIL: str = "WASAPI silent render keeper unavailable"
    MSG_WINDOWS_ONLY: str = "WASAPI is only supported on Windows"
    MSG_LOOPBACK_NON_WIN: str = "WASAPI loopback unavailable on non-Windows"
    MSG_OPEN_ENDPOINT_FAIL: str = "Failed to open render endpoint for loopback"
    MSG_ACTIVATE_CLIENT_FAIL: str = "Failed to activate IAudioClient"
    MSG_READ_MIX_FMT_FAIL: str = "Failed to read loopback mix format"
    MSG_GET_CAPTURE_SVC_FAIL: str = "Failed to get IAudioCaptureClient service"
    MSG_GET_RENDER_SVC_FAIL: str = "Failed to get IAudioRenderClient service"
    MSG_START_FAIL: str = "Failed to start the speaker capture"
    MSG_CAPTURE_LOST: str = "Speaker capture for echo cancelling lost; waiting for the speaker"
    MSG_SPEAKER_GONE: str = "Speaker removed, changed, or no longer the default"
    MSG_CAPTURE_RUNNING: str = "Speaker capture for echo cancelling is running"

