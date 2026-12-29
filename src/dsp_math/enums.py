"""Equalizer enumerations shared by the curve interpolators and the section designer."""

from enum import Enum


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
