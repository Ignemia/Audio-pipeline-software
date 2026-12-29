"""Limits of the hardware report."""


class HardwareConstants:
    """Single home of the numbers of docs/plans/m21_hardware_tier_plan.md, section 5."""

    MB_PER_GB: int = 1024
    LOW_RAM_GB: int = 8
    HIGH_RAM_GB: int = 32
    USABLE_RAM_SHARE: float = 0.9  # the system keeps a part of the memory for itself
    LOW_CARD_GB: int = 4
    HIGH_CARD_GB: int = 12
    USABLE_CARD_SHARE: float = 0.95  # a card with 12 GB reports 11994 MB; 11 GB must not pass
    LARGE_CARD_GB: int = 6  # below, Inworld may be too much

    COMFORT_P95_MS: float = 7.0  # of the 10 ms that DenoiseConstants.SPEED_LIMIT_P95_MS allows
    MIN_FAST_CORES: int = 4
    MANY_FAST_CORES: int = 8

    THREAD_NAME: str = "hardware-report"
    MSG_READ_FAILED: str = "The parts of this computer cannot be read"
    MSG_JUDGE_FAILED: str = "The models cannot be judged for this computer"
    MSG_WARNINGS_FAILED: str = "The hardware warnings cannot be listed"
