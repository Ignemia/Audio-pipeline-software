"""Enumerations of ParametricCrossfader."""

from enum import Enum


class FadeCurve(Enum):
    """Shape of a crossfade; both gains always sum to 1."""

    LINEAR = "linear"
    RAISED_COSINE = "raised_cosine"
