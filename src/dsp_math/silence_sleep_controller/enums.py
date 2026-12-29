"""Enumerations of SilenceSleepController."""

from enum import StrEnum


class SleepState(StrEnum):
    """Whether a filter works, lets the last sound out, or rests."""

    ACTIVE = "active"
    DRAINING = "draining"
    ASLEEP = "asleep"
