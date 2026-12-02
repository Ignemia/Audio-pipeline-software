"""Headroom measurement from a block's peak."""

import numpy as np

from src.dsp_math import DspPrimitiveConstants, DspUnitConverter, LevelMeter


class HeadroomMeter:
    """Headroom in dB below full scale."""

    @classmethod
    def headroom_db(cls, buf: np.ndarray, n: int) -> float:
        """Return -20*log10(max(peak, epsilon)) for buf[:n]."""
        peak = LevelMeter.peak(buf[:n])
        return -DspUnitConverter.linear_to_db(max(peak, DspPrimitiveConstants.EPSILON))
