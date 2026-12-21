"""Parameter keys shared by the voice-driven gate nodes."""


class VoiceGateParamKeys:
    """Keys with the same meaning in every voice gate, matching the webapp state."""

    PRESET: str = "preset"
    SENSITIVITY: str = "sensitivity"
    GATE_MODE: str = "gateMode"
    FAIL_POLICY: str = "failPolicy"
    ON_THRESH: str = "onThresh"
    OFF_THRESH: str = "offThresh"
    ONSET_MS: str = "onsetMs"
    HANGOVER_MS: str = "hangoverMs"
    MIN_HOLD_MS: str = "minHoldMs"
    PTT_RELEASE_ALIGN: str = "pttReleaseAlign"
    LOOKAHEAD_MS: str = "lookaheadMs"
    ATTACK_MS: str = "attackMs"
    RELEASE_MS: str = "releaseMs"
    SMOOTH_MS: str = "smoothMs"
    FLOOR_DB: str = "floorDb"
    MIN_LEVEL_DB: str = "minLevelDb"
