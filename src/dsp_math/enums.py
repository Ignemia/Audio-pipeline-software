"""DSP math enumerations."""

from enum import Enum


class FilterKind(Enum):
    """Supported Butterworth response types."""

    HIGHPASS = "highpass"
    LOWPASS = "lowpass"


class InputSampleType(Enum):
    """Supported hardware PCM input sample formats."""

    FLOAT32 = "float32"
    INT16 = "int16"
    INT24 = "int24"
