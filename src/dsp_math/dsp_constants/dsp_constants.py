"""Single source of truth for DSP unit and scalar constants."""

import math


class DspConstants:
    """Scalar identities, decibel factors and filter design values."""

    ZERO: float = 0.0
    UNITY: float = 1.0
    HALF: float = 0.5
    TWO_PI: float = 2.0 * math.pi
    SQRT_TWO: float = math.sqrt(2.0)
    DB_AMP_FACTOR: float = 20.0
    DB_POWER_FACTOR: float = 10.0
    # Each filter order adds this much slope, as slope names give it (nominal: 20*log10(2)).
    DB_PER_OCTAVE_PER_ORDER: int = 6
    # ln(1000): over RT60 the amplitude falls by 60 dB; the power falls twice as fast.
    RT60_LN1000: float = 6.907755278982137
    DB_BASE: float = 10.0
    # Highest corner or centre frequency of a designed filter, as a part of the SAMPLE RATE.
    MAX_CORNER_TO_SAMPLE_RATE: float = 0.45
