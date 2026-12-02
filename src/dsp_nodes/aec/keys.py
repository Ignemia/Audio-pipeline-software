"""AEC Parameter and telemetry keys.."""




class AecParamKeys:
    """Canonical parameter identifiers matching frontend mockup & REST payloads."""

    CANCEL_SPEAKER_LOOP: str = "cancelSpeakerLoop"
    REF_DEVICE: str = "refDevice"
    AEC_STRENGTH: str = "aecStrength"
    TAIL_MS: str = "tailMs"
    DELAY_MODE: str = "delayMode"
    MANUAL_DELAY_MS: str = "manualDelayMs"
    STEP_SIZE: str = "stepSize"
    DTD_SENSITIVITY: str = "dtdSensitivity"
    RES_DEPTH_DB: str = "resDepthDb"
    GAIN_FLOOR_DB: str = "gainFloorDb"
    DEREVERB_ENABLED: str = "dereverbEnabled"
    DEREVERB_STRENGTH: str = "dereverbStrength"
    ROOM_RT60_MS: str = "roomRt60Ms"
    EARLY_REFLECT_MS: str = "earlyReflectMs"
    DIVERGENCE_GUARD: str = "divergenceGuard"


class AecTelemetryKeys:
    """Canonical custom telemetry keys emitted by EchoCancellationNode."""

    LOOPBACK_DBFS: str = "loopback_dbfs"
    LOOPBACK_ACTIVE: str = "loopback_active"
    ESTIMATED_DELAY_MS: str = "estimated_delay_ms"
    DELAY_LOCKED: str = "delay_locked"
    ERLE_DB: str = "erle_db"
    DTD_ACTIVE: str = "dtd_active"
    DEREVERB_REDUCTION_DB: str = "dereverb_reduction_db"
    DIVERGENCE_RESETS: str = "divergence_resets"
    AEC_STATE: str = "aec_state"
    HOWL_BINS_SUPPRESSED: str = "howl_bins_suppressed"
