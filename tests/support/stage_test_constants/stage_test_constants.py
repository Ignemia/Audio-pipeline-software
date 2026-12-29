"""Shared geometry and bounds for GainStage, CeilingCap, and HeadroomMeter tests."""


class StageTestConstants:
    """Shared geometry for stage tests."""

    RATE: int = 48000
    BLOCK: int = 128
    MIN_DB: float = -24.0
    MAX_DB: float = 24.0
    SMOOTH_MS: float = 5.0
    MAX_SMOOTH_MS: float = 30.0
    SIX_DB: float = 6.0206
    HALF_PEAK_HEADROOM_DB: float = 6.0206
    SILENCE_HEADROOM_DB: float = 120.0
    MSG_GAIN: str = "bad gain"
    MSG_SMOOTH: str = "bad smooth"
    MSG_CAP: str = "bad cap"
    HUGE: float = 1e9
