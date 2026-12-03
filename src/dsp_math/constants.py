"""Single source of truth for DSP unit and scalar constants shared by every node and primitive."""

import math


class DspConstants:
    """Scalar identities, time units, and decibel factors. Defined here once; never redefined
    elsewhere.
    """

    ZERO: float = 0.0
    UNITY: float = 1.0
    HALF: float = 0.5
    TWO_PI: float = 2.0 * math.pi
    MS_PER_SEC: float = 1000.0
    DB_AMP_FACTOR: float = 20.0
    DB_POWER_FACTOR: float = 10.0
    DB_BASE: float = 10.0
