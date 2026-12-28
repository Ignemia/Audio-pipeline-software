"""Shared geometry, parameter-key literals and tolerances for the M13 Speech Gate tests."""


class SpeechGateTestConstants:
    """Literals follow docs/plans/m13_neural_speech_gate_plan.md sections 3-5."""

    MODULE_NODES: str = "src.dsp_nodes.speech_gate"
    MODULE_CORE: str = "src.dsp_core"
    MODULE_MATH: str = "src.dsp_math"
    MODULE_TOOLS_FETCHER: str = "tools.model_fetcher"
    RATE: int = 48000
    MODEL_RATE: int = 16000
    BLOCK: int = 128
    HOP_SILERO: int = 512
    HOP_20MS: int = 320
    TOL_S: float = 0.020
    BLOCK_SLACK_S: float = 0.003
    OPEN_DB_TOL: float = 0.1
    CLOSED_MAX_DBFS: float = -90.0
    KEY_PRESET: str = "preset"
    KEY_SENSITIVITY: str = "sensitivity"
    KEY_GATE_MODE: str = "gateMode"
    KEY_FAIL_POLICY: str = "failPolicy"
    KEY_BACKEND: str = "backend"
    KEY_ON: str = "onThresh"
    KEY_OFF: str = "offThresh"
    KEY_ONSET: str = "onsetMs"
    KEY_HANGOVER: str = "hangoverMs"
    KEY_MIN_HOLD: str = "minHoldMs"
    KEY_LOOKAHEAD: str = "lookaheadMs"
    KEY_ATTACK: str = "attackMs"
    KEY_RELEASE: str = "releaseMs"
    KEY_SMOOTH: str = "smoothMs"
    KEY_FLOOR: str = "floorDb"
    KEY_MODEL_PATH: str = "modelPath"
    KEY_SINGING: str = "singingOpensGate"
    KEY_PTT_ALIGN: str = "pttReleaseAlign"
    TEL_GAIN: str = "gain_linear"
    TEL_LATENCY: str = "latency_samples"
    TEL_FAULT: str = "vad_fault"
    TEL_CLIP_RISK: str = "onset_clip_risk"
    TEL_MODEL_LOADED: str = "model_loaded"
    TEL_DROPPED: str = "frames_dropped"
    TEL_ACTIVE: str = "speech_active"
    TEL_WARMUP: str = "warmup_remaining"
    MODE_GATE: str = "gate"
    MODE_OBSERVE: str = "observe"
    POLICY_OPEN: str = "fail_open"
    POLICY_CLOSED: str = "fail_closed"
    BACKEND_HEURISTIC: str = "heuristic"
    BACKEND_SILERO: str = "silero_onnx"
    BACKEND_RESONANT: str = "resonant_cnn"
    CLOSED_PEAK: float = 0.01
    PRESET_CUSTOM: str = "custom"
    LOOKAHEAD_CHOICES_MS: tuple = (20, 40, 60, 75, 100, 150, 250, 1000, 4000)  # samples of 20-4000
    DEFAULT_LOOKAHEAD_MS: int = 120
    DEFAULT_ON: float = 0.50
    DEFAULT_OFF: float = 0.35
    OFF_FLOOR: float = 0.01
    THRESH_GAP_MIN: float = 0.05
    SILERO_SHA256: str = "F6F4407B41E05E277E7F5CFD9B9AE957B1DFE763C6076A934734C0B448E09B31"
    SILERO_CONTEXT: int = 64
    SILERO_STATE_SHAPE: tuple = (2, 1, 128)
    WARMUP_HOPS: int = 10
    ROUTE_STREAM: str = "/api/hooks/vad/stream"
    ROUTE_STATUS: str = "/api/hooks/vad/status"
    ROUTE_TEST: str = "/api/hooks/vad/test"
    LABEL_CORPUS_DIR: str = "tests/samples/vad"
