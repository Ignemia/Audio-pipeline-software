"""Canonical parameter keys for SpeechGateNode (plan section 4)."""


class SpeechGateParamKeys:
    """Canonical parameter keys matching the webapp JSON state."""

    PRESET: str = "preset"
    SENSITIVITY: str = "sensitivity"
    GATE_MODE: str = "gateMode"
    FAIL_POLICY: str = "failPolicy"
    BACKEND: str = "backend"
    ON_THRESH: str = "onThresh"
    OFF_THRESH: str = "offThresh"
    ONSET_MS: str = "onsetMs"
    HANGOVER_MS: str = "hangoverMs"
    MIN_HOLD_MS: str = "minHoldMs"
    SINGING_OPENS_GATE: str = "singingOpensGate"
    PTT_RELEASE_ALIGN: str = "pttReleaseAlign"
    LOOKAHEAD_MS: str = "lookaheadMs"
    ATTACK_MS: str = "attackMs"
    RELEASE_MS: str = "releaseMs"
    SMOOTH_MS: str = "smoothMs"
    FLOOR_DB: str = "floorDb"
    MODEL_PATH: str = "modelPath"
