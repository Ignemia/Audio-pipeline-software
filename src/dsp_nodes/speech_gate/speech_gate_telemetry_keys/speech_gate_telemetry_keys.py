"""Canonical telemetry custom_metrics keys emitted by SpeechGateNode."""


class SpeechGateTelemetryKeys:
    """Canonical telemetry custom_metrics keys emitted by SpeechGateNode."""

    SPEECH_PROBABILITY: str = "speech_probability"
    SPEECH_ACTIVE: str = "speech_active"
    VAD_STATE: str = "vad_state"
    VAD_BACKEND: str = "vad_backend"
    VAD_DECISION_LATENCY_MS: str = "vad_decision_latency_ms"
    VAD_INFERENCE_US: str = "vad_inference_us"
    VAD_FAULT: str = "vad_fault"
    LATENCY_SAMPLES: str = "latency_samples"
    GAIN_LINEAR: str = "gain_linear"
    ONSET_CLIP_RISK: str = "onset_clip_risk"
    FRAMES_DROPPED: str = "frames_dropped"
    MODEL_LOADED: str = "model_loaded"
    WARMUP_REMAINING: str = "warmup_remaining"
    INPUT_LEVEL_DBFS: str = "input_level_dbfs"
    LEVEL_GATE_OPEN: str = "level_gate_open"
    VAD_HOPS_DROPPED: str = "vad_hops_dropped"
