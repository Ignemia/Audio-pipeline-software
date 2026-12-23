"""Canonical telemetry custom_metrics keys emitted by FormantVadNode."""


class FormantVadTelemetryKeys:
    """Speech Gate's names where the meaning is the same, plus the voice kind and five bands."""

    SPEECH_PROBABILITY: str = "speech_probability"
    SPEECH_ACTIVE: str = "speech_active"
    VAD_STATE: str = "vad_state"
    VAD_BACKEND: str = "vad_backend"
    VAD_INFERENCE_US: str = "vad_inference_us"
    VAD_FAULT: str = "vad_fault"
    MODEL_LOADED: str = "model_loaded"
    LATENCY_SAMPLES: str = "latency_samples"
    GAIN_LINEAR: str = "gain_linear"
    WARMUP_REMAINING: str = "warmup_remaining"
    INPUT_LEVEL_DBFS: str = "input_level_dbfs"
    LEVEL_GATE_OPEN: str = "level_gate_open"
    VOICE_KIND: str = "voice_kind"  # none, speech, whisper or singing
    FORMANT_BASE_HZ: tuple[str, str, str, str, str] = (
        "formant1_base_hz",
        "formant2_base_hz",
        "formant3_base_hz",
        "formant4_base_hz",
        "formant5_base_hz",
    )
    FORMANT_RANGE_HZ: tuple[str, str, str, str, str] = (
        "formant1_range_hz",
        "formant2_range_hz",
        "formant3_range_hz",
        "formant4_range_hz",
        "formant5_range_hz",
    )
