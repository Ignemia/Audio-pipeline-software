"""DSP math enumerations."""

from enum import Enum


class FilterKind(Enum):
    """Supported Butterworth response types."""

    HIGHPASS = "highpass"
    LOWPASS = "lowpass"
    BANDSTOP = "bandstop"


class CurveType(Enum):
    """Ways of drawing the equalizer curve."""

    PCHIP = "pchip"
    BEZIER = "bezier"
    BSPLINE = "bspline"
    POLYLINE = "polyline"
    ARC = "arc"
    HANDLES = "handles"


class EqSectionKind(Enum):
    """Filter shape of one equalizer band."""

    BELL = "bell"
    LOW_SHELF = "low_shelf"
    HIGH_SHELF = "high_shelf"


class InputSampleType(Enum):
    """Supported hardware PCM input sample formats."""

    FLOAT32 = "float32"
    INT16 = "int16"
    INT24 = "int24"
