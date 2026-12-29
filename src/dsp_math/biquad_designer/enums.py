"""Enumerations of BiquadDesigner."""

from enum import Enum


class FilterKind(Enum):
    """Supported Butterworth response types."""

    HIGHPASS = "highpass"
    LOWPASS = "lowpass"
    BANDSTOP = "bandstop"
