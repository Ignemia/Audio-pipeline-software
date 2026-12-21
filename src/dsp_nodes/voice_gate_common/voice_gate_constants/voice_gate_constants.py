"""Level and event-ring values shared by every voice-driven gate node."""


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
