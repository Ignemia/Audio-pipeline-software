"""Canonical parameter keys for SpeechGateNode."""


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
    PTT_RELEASE_ALIGN: str = "pttReleaseAlign"
    LOOKAHEAD_MS: str = "lookaheadMs"
    ATTACK_MS: str = "attackMs"
    RELEASE_MS: str = "releaseMs"
    SMOOTH_MS: str = "smoothMs"
    FLOOR_DB: str = "floorDb"
    MIN_LEVEL_DB: str = "minLevelDb"

    MACRO_KEYS: tuple[str, ...] = (PRESET, SENSITIVITY)  # they choose other values
