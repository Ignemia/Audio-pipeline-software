"""Bounds, defaults, model pins and messages for SpeechGateNode (plan section 4)."""

from src.dsp_nodes.voice_gate_common.voice_gate_constants import VoiceGateConstants


class SpeechGateConstants:
    """Bounds, defaults, model pins and messages for SpeechGateNode."""

    DEFAULT_NAME: str = "Speech Gate"
    MODEL_SAMPLE_RATE: int = 16000
    MS_PER_S: float = 1000.0
    US_PER_S: float = 1_000_000.0

    # Silero VAD v5 (MIT), fetched by the user, never redistributed (Q2).
    SILERO_HOP_SAMPLES: int = 512
    SILERO_CONTEXT_SAMPLES: int = 64
    SILERO_STATE_SHAPE: tuple[int, int, int] = (2, 1, 128)
    SILERO_SHA256: str = "F6F4407B41E05E277E7F5CFD9B9AE957B1DFE763C6076A934734C0B448E09B31"
    SILERO_SIZE_BYTES: int = 2204103
    SILERO_UPSTREAM_COMMIT: str = "446da2ad95fc90d67a3b12e12ea3f5410b9b3ec4"
    SILERO_UPSTREAM_URL: str = (
        "https://raw.githubusercontent.com/snakers4/silero-vad/"
        "446da2ad95fc90d67a3b12e12ea3f5410b9b3ec4/src/silero_vad/data/silero_vad.onnx"
    )
    SILERO_INPUT_NAMES: tuple[str, str, str] = ("input", "state", "sr")
    SILERO_FILE_NAME: str = "silero_vad.onnx"
    MODEL_DIR_REL: str = "assets/models"
    REPO_MARKER_FILE: str = "pyproject.toml"
    HASH_CHUNK_BYTES: int = 1 << 16
    ONNX_MODULE: str = "onnxruntime"

    # Heuristic fallback (voice_activity_hook.md heritage).
    HEURISTIC_HOP_SAMPLES: int = 320
    HEURISTIC_FFT_SIZE: int = 512
    HEURISTIC_BAND_LO_HZ: float = 300.0
    HEURISTIC_BAND_HI_HZ: float = 3400.0
    HEURISTIC_SFM_NOISE: float = 0.45
    HEURISTIC_SFM_TONAL: float = 0.10
    HEURISTIC_SNR_LO_DB: float = 3.0
    HEURISTIC_SNR_HI_DB: float = 12.0
    HEURISTIC_FLOOR_SUBWINDOW_HOPS: int = 25
    HEURISTIC_SILENCE_POWER: float = 1e-12
    POWER_EPS: float = 1e-20

    # Engine geometry.
    SAMPLE_RING_CAPACITY: int = 16384
    MIN_LOOKAHEAD_MS: int = VoiceGateConstants.MIN_LOOKAHEAD_MS
    MAX_LOOKAHEAD_MS: int = VoiceGateConstants.MAX_LOOKAHEAD_MS
    DEFAULT_LOOKAHEAD_MS: int = VoiceGateConstants.DEFAULT_LOOKAHEAD_MS
    INITIAL_SCRATCH_CAPACITY: int = 4096
    SYNC_RESULT_CAPACITY: int = 64
    HOP_QUEUE_CAPACITY: int = 256  # KD-018 C1: every async hop decision reaches the FSM
    WARMUP_HOPS: int = 10
    STALL_MS: int = 500
    WORKER_IDLE_SLEEP_MS: int = 2
    WORKER_JOIN_TIMEOUT_S: float = 2.0
    WORKER_THREAD_NAME: str = "speech-gate-vad"
    EVENT_RING_CAPACITY: int = VoiceGateConstants.EVENT_RING_CAPACITY
    ONSET_SAFETY_MS: float = 5.0
    ONSET_RISK_HOPS: int = 2
    THRESH_GAP_MIN: float = VoiceGateConstants.THRESH_GAP_MIN
    OFF_THRESH_FLOOR: float = VoiceGateConstants.OFF_THRESH_FLOOR
    GEOMETRY_CLOSED_GAIN: float = 1e-6
    FADE_HALF: float = 0.5

    # Parameter domains and defaults.
    MIN_SENSITIVITY: float = VoiceGateConstants.MIN_SENSITIVITY
    MAX_SENSITIVITY: float = VoiceGateConstants.MAX_SENSITIVITY
    DEFAULT_SENSITIVITY: float = VoiceGateConstants.DEFAULT_SENSITIVITY
    SENS_ON_AT_ZERO: float = VoiceGateConstants.SENS_ON_AT_ZERO
    SENS_ON_SPAN: float = VoiceGateConstants.SENS_ON_SPAN
    SENS_OFF_GAP: float = VoiceGateConstants.SENS_OFF_GAP
    MIN_ON_THRESH: float = VoiceGateConstants.MIN_ON_THRESH
    MAX_ON_THRESH: float = VoiceGateConstants.MAX_ON_THRESH
    DEFAULT_ON_THRESH: float = VoiceGateConstants.DEFAULT_ON_THRESH
    MIN_OFF_THRESH: float = VoiceGateConstants.MIN_OFF_THRESH
    MAX_OFF_THRESH: float = VoiceGateConstants.MAX_OFF_THRESH
    DEFAULT_OFF_THRESH: float = VoiceGateConstants.DEFAULT_OFF_THRESH
    MIN_ONSET_MS: float = VoiceGateConstants.MIN_ONSET_MS
    MAX_ONSET_MS: float = VoiceGateConstants.MAX_ONSET_MS
    DEFAULT_ONSET_MS: float = VoiceGateConstants.DEFAULT_ONSET_MS
    MIN_HANGOVER_MS: float = VoiceGateConstants.MIN_HANGOVER_MS
    MAX_HANGOVER_MS: float = VoiceGateConstants.MAX_HANGOVER_MS
    DEFAULT_HANGOVER_MS: float = VoiceGateConstants.DEFAULT_HANGOVER_MS
    MIN_HOLD_MS: float = VoiceGateConstants.MIN_HOLD_MS
    MAX_HOLD_MS: float = VoiceGateConstants.MAX_HOLD_MS
    DEFAULT_HOLD_MS: float = VoiceGateConstants.DEFAULT_HOLD_MS
    MIN_ATTACK_MS: float = VoiceGateConstants.MIN_ATTACK_MS
    MAX_ATTACK_MS: float = VoiceGateConstants.MAX_ATTACK_MS
    DEFAULT_ATTACK_MS: float = VoiceGateConstants.DEFAULT_ATTACK_MS
    MIN_RELEASE_MS: float = VoiceGateConstants.MIN_RELEASE_MS
    MAX_RELEASE_MS: float = VoiceGateConstants.MAX_RELEASE_MS
    DEFAULT_RELEASE_MS: float = VoiceGateConstants.DEFAULT_RELEASE_MS
    MIN_SMOOTH_MS: float = VoiceGateConstants.MIN_SMOOTH_MS
    MAX_SMOOTH_MS: float = VoiceGateConstants.MAX_SMOOTH_MS
    DEFAULT_SMOOTH_MS: float = VoiceGateConstants.DEFAULT_SMOOTH_MS
    MIN_FLOOR_DB: float = VoiceGateConstants.MIN_FLOOR_DB
    MAX_FLOOR_DB: float = VoiceGateConstants.MAX_FLOOR_DB
    DEFAULT_FLOOR_DB: float = VoiceGateConstants.DEFAULT_FLOOR_DB
    # Minimum input level (plan 13-001b): MIN_LEVEL_OFF_DB disables the level condition.
    MIN_LEVEL_OFF_DB: float = VoiceGateConstants.MIN_LEVEL_OFF_DB
    MAX_LEVEL_DB: float = VoiceGateConstants.MAX_LEVEL_DB
    DEFAULT_MIN_LEVEL_DB: float = VoiceGateConstants.DEFAULT_MIN_LEVEL_DB
    LEVEL_HYSTERESIS_DB: float = VoiceGateConstants.LEVEL_HYSTERESIS_DB
    LEVEL_ATTACK_MS: float = VoiceGateConstants.LEVEL_ATTACK_MS
    LEVEL_RELEASE_MS: float = VoiceGateConstants.LEVEL_RELEASE_MS
    LEVEL_FLOOR_DB: float = VoiceGateConstants.LEVEL_FLOOR_DB
    LEVEL_FLOOR_POWER: float = VoiceGateConstants.LEVEL_FLOOR_POWER
    DEFAULT_SINGING_OPENS_GATE: bool = False
    DEFAULT_PTT_RELEASE_ALIGN: bool = VoiceGateConstants.DEFAULT_PTT_RELEASE_ALIGN
    DEFAULT_MODEL_PATH: str = ""

    MSG_INVALID_FLOAT: str = VoiceGateConstants.MSG_INVALID_FLOAT
    MSG_INVALID_BOOL: str = VoiceGateConstants.MSG_INVALID_BOOL
    MSG_INVALID_CHOICE: str = VoiceGateConstants.MSG_INVALID_CHOICE
    MSG_INVALID_LOOKAHEAD: str = VoiceGateConstants.MSG_INVALID_LOOKAHEAD
    MSG_INVALID_PATH: str = "modelPath must be a string"
    MSG_UNKNOWN_PARAM: str = "Unknown speech gate parameter"
    MSG_MODEL_MISSING: str = "VAD model file not found (fetch it with tools/model_fetcher)"
    MSG_MODEL_HASH: str = "VAD model SHA-256 does not match the pinned Silero v5 hash"
    MSG_MODEL_OK: str = "VAD model verified"
    MSG_ONNX_MISSING: str = "onnxruntime is not installed"
    MSG_ONNX_LOADED: str = "ONNX session loaded"
    MSG_ONNX_IO: str = "ONNX model inputs do not match the Silero v5 contract"
    MSG_BACKEND_UNKNOWN: str = "Unknown VAD backend"
    MSG_RUNNER_OK: str = "VAD runner created"
    MSG_WORKER_STARTED: str = "VAD worker started"
    MSG_WORKER_STOPPED: str = "VAD worker stopped"
    MSG_WORKER_CONFIGURED: str = "VAD worker configured"
