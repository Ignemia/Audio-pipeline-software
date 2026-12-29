"""Bounds, defaults, model pins and messages for SpeechGateNode."""

from src.dsp_core import DspBaseConstants


class SpeechGateConstants:
    """Bounds, defaults, model pins and messages for SpeechGateNode."""

    DEFAULT_NAME: str = "Speech Gate"
    LOG_COMPONENT: str = "speech_gate"
    MODEL_SAMPLE_RATE: int = 16000

    # Silero VAD v5 (MIT), fetched by the user, never redistributed.
    SILERO_HOP_SAMPLES: int = 512
    SILERO_CONTEXT_SAMPLES: int = 64
    SILERO_STATE_SHAPE: tuple[int, int, int] = (2, 1, 128)
    SILERO_INPUT_NAMES: tuple[str, str, str] = ("input", "state", "sr")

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
    SAMPLE_RING_CAPACITY: int = 16384  # smallest; m_configure sizes it for the host rate
    RING_BLOCKS: int = 2  # largest blocks the sample ring holds
    MIN_LOOKAHEAD_MS: int = 20
    MAX_LOOKAHEAD_MS: int = 4000  # user range 20 ms - 4 s
    DEFAULT_LOOKAHEAD_MS: int = 120  # no clipped soft onsets
    INITIAL_SCRATCH_CAPACITY: int = DspBaseConstants.MAX_BLOCK_SAMPLES
    HOP_QUEUE_CAPACITY: int = 256  # KD-018 C1: every async hop decision reaches the FSM
    WARMUP_HOPS: int = 10
    MAX_UNUSABLE_HOPS: int = 2  # this many in a row are a fault, until a usable one
    STALL_MS: int = 500
    STALL_MIN_BLOCKS: int = 2  # one long block is no stall: its decision comes with the next
    WORKER_IDLE_SLEEP_MS: int = 2
    WORKER_JOIN_TIMEOUT_S: float = 2.0
    WORKER_THREAD_NAME: str = "speech-gate-vad"
    EVENT_RING_CAPACITY: int = 64
    ONSET_SAFETY_MS: float = 5.0
    ONSET_RISK_HOPS: int = 2
    THRESH_GAP_MIN: float = 0.05
    OFF_THRESH_FLOOR: float = 0.01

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
    # Minimum input level: MIN_LEVEL_OFF_DB disables the level condition.
    MIN_LEVEL_OFF_DB: float = -80.0
    MAX_LEVEL_DB: float = -10.0
    DEFAULT_MIN_LEVEL_DB: float = -50.0
    LEVEL_HYSTERESIS_DB: float = 6.0
    MUTE_TAIL_MS: float = 10.0  # the last value of a gate that failed closed decays to zero
    LEVEL_ATTACK_MS: float = 5.0
    LEVEL_RELEASE_MS: float = 120.0
    LEVEL_FLOOR_POWER: float = 1e-12
    LEVEL_FLOOR_DB: float = DspBaseConstants.SILENCE_DBFS  # the level of LEVEL_FLOOR_POWER
    DEFAULT_PTT_RELEASE_ALIGN: bool = True

    THRESHOLD_DECIMALS: int = 6  # derived on / off thresholds
    DECISION_LATENCY_DECIMALS: int = 2  # telemetry, ms
    INFERENCE_US_DECIMALS: int = 1  # telemetry, microseconds
    LEVEL_DB_DECIMALS: int = 1  # telemetry, dBFS

    MSG_INVALID_FLOAT: str = "A value of the speech gate is too low or too high"
    MSG_INVALID_BOOL: str = "A switch of the speech gate can only be on or off"
    MSG_INVALID_CHOICE: str = "The speech gate does not know this choice"
    MSG_INVALID_LOOKAHEAD: str = (
        "The look-ahead must be a whole number of milliseconds "
        f"between {MIN_LOOKAHEAD_MS} and {MAX_LOOKAHEAD_MS}"
    )
    MSG_MODEL_UNKNOWN: str = "The Silero model is missing from the catalog"
    MSG_ONNX_IO: str = "ONNX model inputs do not match the Silero v5 contract"
    MSG_BACKEND_UNKNOWN: str = "Unknown VAD backend"
    MSG_RUNNER_OK: str = "VAD runner created"
    MSG_WORKER_STARTED: str = "VAD worker started"
    MSG_WORKER_STOPPED: str = "VAD worker stopped"
    MSG_WORKER_CONFIGURED: str = "VAD worker configured"
    MSG_RUNNER_REQUIRED: str = "VAD runner is required"
    MSG_INVALID_HOP: str = "Invalid hop"
    MSG_WORKER_CONFIGURE_FAILED: str = "VAD worker configure failed"
    MSG_WORKER_START_FAILED: str = "VAD worker start failed"
    MSG_WORKER_NOT_RESTARTED: str = "The speech detection thread did not start again"
    MSG_WORKER_STOP_FAILED: str = "VAD worker stop failed"
    MSG_WORKER_LEFT: str = "A busy speech detection thread was replaced by a new one"
    MSG_DETECTOR_FAILED: str = "Speech detection failed"
    MSG_UNUSABLE_HOPS: str = "The speech detector gives no usable answer"
    MSG_DETECTOR_REPLACED: str = "The chosen speech detector could not load, another one runs"
    MSG_DETECTOR_KEPT: str = "The present speech detector goes on, the chosen one did not load"
    MSG_RUNNER_FAILED: str = "VAD runner creation failed"
    MSG_SILERO_LOAD_FAILED: str = "Silero load failed"
    MSG_NOT_LOADED_AHEAD: str = "The speech detector was not loaded before the change"
    MSG_RELOAD_NOT_PREPARED: str = "No detector was prepared for this speech gate"
    MSG_RELOAD_STALE: str = (
        "The speech gate's detector settings changed while the model was loading"
    )
    MSG_RELOAD_REFUSED: str = "The speech gate could not take over the detector"
    MSG_RELOAD_FALLBACK: str = (
        "The model file is installed, but the speech gate still runs a fallback detector "
        "(is onnxruntime installed?)"
    )
    MSG_BACKEND_SWITCH_FAILED: str = "Backend switch failed"
    MSG_STORE_FAILED: str = "Speech gate parameter could not be stored"
    MSG_APPLY_FAILED: str = "The speech gate could not take over the setting"
    MSG_PARAM_UPDATED: str = "Parameter '{name}' updated"
    MSG_PARAM_FAILED: str = "Failed setting SpeechGate parameter"
    MSG_SAMPLE_RATE_FAILED: str = "Sample rate update failed"
