"""Headroom measurement from a block's peak."""

import numpy as np

from src.dsp_math import DspPrimitiveConstants, DspUnitConverter, LevelMeter


class HeadroomMeter:
    """Headroom in dB below full scale."""

    @staticmethod
    def s_HeadroomDb(buf: np.ndarray, n: int) -> float:
        """Return -20*log10(max(peak, epsilon)) for buf[:n]."""
        try:
            if buf is None or n <= 0:
                return -DspUnitConverter.s_LinearToDb(DspPrimitiveConstants.EPSILON)
            peak = LevelMeter.s_Peak(buf[:n])
            return -DspUnitConverter.s_LinearToDb(max(peak, DspPrimitiveConstants.EPSILON))
        except Exception:
            return 0.0
        finally:
            pass
