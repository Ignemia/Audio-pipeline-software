"""DSP math enumerations."""

from enum import Enum, StrEnum


class FilterKind(Enum):
    """Supported Butterworth response types."""

    HIGHPASS = "highpass"
    LOWPASS = "lowpass"


class InputSampleType(Enum):
    """Supported hardware PCM input sample formats."""

    FLOAT32 = "float32"
    INT16 = "int16"
    INT24 = "int24"


class SleepState(StrEnum):
    """Whether a filter works, lets the last sound out, or rests."""

    ACTIVE = "active"
    DRAINING = "draining"
    ASLEEP = "asleep"
