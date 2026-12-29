"""Enumerations of the equalizer curves and sections and of the level detectors."""

from enum import Enum

from src.dsp_core import TextEnum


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


class LevelDetectMode(TextEnum):
    """What the level detector of a compressor or gate follows in its side chain."""

    RMS = "RMS"
    PEAK = "Peak"
