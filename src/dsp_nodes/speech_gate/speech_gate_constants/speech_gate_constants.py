"""Bounds, defaults, model pins and messages for SpeechGateNode (plan section 4)."""

from src.dsp_inference.inference_constants import InferenceConstants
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
    SILERO_SHA256: str = InferenceConstants.SILERO_SHA256
    SILERO_SIZE_BYTES: int = InferenceConstants.SILERO_SIZE_BYTES
    SILERO_UPSTREAM_COMMIT: str = InferenceConstants.SILERO_UPSTREAM_COMMIT
    SILERO_UPSTREAM_URL: str = InferenceConstants.SILERO_UPSTREAM_URL
    SILERO_INPUT_NAMES: tuple[str, str, str] = ("input", "state", "sr")
    SILERO_FILE_NAME: str = InferenceConstants.SILERO_FILE_NAME
    MODEL_DIR_REL: str = InferenceConstants.MODEL_DIR_REL
    REPO_MARKER_FILE: str = InferenceConstants.REPO_MARKER_FILE
    ONNX_MODULE: str = InferenceConstants.ONNX_MODULE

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
    MIN_LOOKAHEAD_MS: int = 20
    MAX_LOOKAHEAD_MS: int = 4000  # plan 13-001c: user range 20 ms - 4 s
    DEFAULT_LOOKAHEAD_MS: int = 120  # plan 13-001c: no clipped soft onsets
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
    THRESH_GAP_MIN: float = 0.05
    OFF_THRESH_FLOOR: float = 0.01
    GEOMETRY_CLOSED_GAIN: float = 1e-6
    FADE_HALF: float = 0.5

    # Parameter domains and defaults.
    MIN_SENSITIVITY: float = 0.0
    MAX_SENSITIVITY: float = 100.0
    DEFAULT_SENSITIVITY: float = 50.0
    SENS_ON_AT_ZERO: float = 0.80
    SENS_ON_SPAN: float = 0.60
    SENS_OFF_GAP: float = 0.15
    MIN_ON_THRESH: float = 0.06
    MAX_ON_THRESH: float = 0.95
    DEFAULT_ON_THRESH: float = 0.50
    MIN_OFF_THRESH: float = 0.01
    MAX_OFF_THRESH: float = 0.90
    DEFAULT_OFF_THRESH: float = 0.35
    MIN_ONSET_MS: float = 0.0
    MAX_ONSET_MS: float = 3000.0
    DEFAULT_ONSET_MS: float = 40.0
    MIN_HANGOVER_MS: float = 0.0
    MAX_HANGOVER_MS: float = 1500.0
    DEFAULT_HANGOVER_MS: float = 300.0
    MIN_HOLD_MS: float = 0.0
    MAX_HOLD_MS: float = 1000.0
    DEFAULT_HOLD_MS: float = 150.0
    MIN_ATTACK_MS: float = 1.0
    MAX_ATTACK_MS: float = 20.0
    DEFAULT_ATTACK_MS: float = 5.0
    MIN_RELEASE_MS: float = 5.0
    MAX_RELEASE_MS: float = 300.0
    DEFAULT_RELEASE_MS: float = 40.0
    MIN_SMOOTH_MS: float = 0.0
    MAX_SMOOTH_MS: float = 100.0
    DEFAULT_SMOOTH_MS: float = 20.0
    MIN_FLOOR_DB: float = -120.0
    MAX_FLOOR_DB: float = 0.0
    DEFAULT_FLOOR_DB: float = -120.0
    SILENT_FLOOR_DB: float = -80.0  # at or below this a closed gate counts as silence
    # Minimum input level (plan 13-001b): MIN_LEVEL_OFF_DB disables the level condition.
    MIN_LEVEL_OFF_DB: float = VoiceGateConstants.MIN_LEVEL_OFF_DB
    MAX_LEVEL_DB: float = -10.0
    DEFAULT_MIN_LEVEL_DB: float = VoiceGateConstants.DEFAULT_MIN_LEVEL_DB
    LEVEL_HYSTERESIS_DB: float = VoiceGateConstants.LEVEL_HYSTERESIS_DB
    LEVEL_ATTACK_MS: float = VoiceGateConstants.LEVEL_ATTACK_MS
    LEVEL_RELEASE_MS: float = VoiceGateConstants.LEVEL_RELEASE_MS
    LEVEL_FLOOR_DB: float = VoiceGateConstants.LEVEL_FLOOR_DB
    LEVEL_FLOOR_POWER: float = VoiceGateConstants.LEVEL_FLOOR_POWER
    DEFAULT_SINGING_OPENS_GATE: bool = False
    DEFAULT_PTT_RELEASE_ALIGN: bool = True
    DEFAULT_MODEL_PATH: str = ""

    MSG_INVALID_FLOAT: str = "Speech gate parameter out of range"
    MSG_INVALID_BOOL: str = "Speech gate flag must be a boolean"
    MSG_INVALID_CHOICE: str = "Speech gate option not recognised"
    MSG_INVALID_LOOKAHEAD: str = "lookaheadMs must be a whole number of ms in [20, 4000]"
    MSG_INVALID_PATH: str = "modelPath must be a string"
    MSG_UNKNOWN_PARAM: str = "Unknown speech gate parameter"
    MSG_MODEL_UNKNOWN: str = "The Silero model is missing from the catalog"
    MSG_ONNX_IO: str = "ONNX model inputs do not match the Silero v5 contract"
    MSG_BACKEND_UNKNOWN: str = "Unknown VAD backend"
    MSG_RUNNER_OK: str = "VAD runner created"
    MSG_WORKER_STARTED: str = "VAD worker started"
    MSG_WORKER_STOPPED: str = "VAD worker stopped"
    MSG_WORKER_CONFIGURED: str = "VAD worker configured"
