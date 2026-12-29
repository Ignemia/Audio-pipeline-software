"""Factors between units of time."""

class TimeUnitConstants:
    """Whole factors, so integer division of clock readings stays exact."""

    NS_PER_US: int = 1_000
    NS_PER_MS: int = 1_000_000
    NS_PER_SEC: int = 1_000_000_000
    US_PER_MS: int = 1_000
    US_PER_SEC: int = 1_000_000
    MS_PER_SEC: int = 1_000
