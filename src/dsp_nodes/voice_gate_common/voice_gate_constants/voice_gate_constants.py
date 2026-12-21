"""Ranges, defaults and messages shared by every voice-driven gate node."""


class VoiceGateConstants:
    """One home for the values the shared gate parts need."""

    EVENT_RING_CAPACITY: int = 64
    MIN_LEVEL_OFF_DB: float = -80.0
    DEFAULT_MIN_LEVEL_DB: float = -50.0
    LEVEL_HYSTERESIS_DB: float = 6.0
    LEVEL_ATTACK_MS: float = 5.0
    LEVEL_RELEASE_MS: float = 120.0
    LEVEL_FLOOR_DB: float = -120.0
    LEVEL_FLOOR_POWER: float = 1e-12
    MIN_SENSITIVITY: float = 0.0
    MAX_SENSITIVITY: float = 100.0
    MIN_ON_THRESH: float = 0.06
    MAX_ON_THRESH: float = 0.95
    MIN_OFF_THRESH: float = 0.01
    MAX_OFF_THRESH: float = 0.90
    MIN_ONSET_MS: float = 0.0
    MAX_ONSET_MS: float = 3000.0
    MIN_HANGOVER_MS: float = 0.0
    MAX_HANGOVER_MS: float = 1500.0
    MIN_HOLD_MS: float = 0.0
    MAX_HOLD_MS: float = 1000.0
    MIN_ATTACK_MS: float = 1.0
    MAX_ATTACK_MS: float = 20.0
    MIN_RELEASE_MS: float = 5.0
    MAX_RELEASE_MS: float = 300.0
    MIN_SMOOTH_MS: float = 0.0
    MAX_SMOOTH_MS: float = 100.0
    MIN_FLOOR_DB: float = -120.0
    MAX_FLOOR_DB: float = 0.0
    MAX_LEVEL_DB: float = -10.0
    DEFAULT_OFF_THRESH: float = 0.35
    DEFAULT_PTT_RELEASE_ALIGN: bool = True
    DEFAULT_LOOKAHEAD_MS: int = 120  # plan 13-001c: no clipped soft onsets
    DEFAULT_SENSITIVITY: float = 50.0
    DEFAULT_ON_THRESH: float = 0.50
    DEFAULT_ONSET_MS: float = 40.0
    DEFAULT_HANGOVER_MS: float = 300.0
    DEFAULT_HOLD_MS: float = 150.0
    DEFAULT_ATTACK_MS: float = 5.0
    DEFAULT_RELEASE_MS: float = 40.0
    DEFAULT_SMOOTH_MS: float = 20.0
    DEFAULT_FLOOR_DB: float = -120.0
    MSG_INVALID_FLOAT: str = "Speech gate parameter out of range"
    MSG_INVALID_BOOL: str = "Speech gate flag must be a boolean"
    MSG_INVALID_CHOICE: str = "Speech gate option not recognised"
    MSG_INVALID_LOOKAHEAD: str = "lookaheadMs must be a whole number of ms in [20, 4000]"
    MIN_LOOKAHEAD_MS: int = 20
    MAX_LOOKAHEAD_MS: int = 4000  # plan 13-001c: user range 20 ms - 4 s
    SENS_ON_AT_ZERO: float = 0.80
    SENS_ON_SPAN: float = 0.60
    OFF_THRESH_FLOOR: float = 0.01
    SENS_OFF_GAP: float = 0.15
    THRESH_GAP_MIN: float = 0.05
    MS_PER_S: float = 1000.0
