"""Monotone piecewise cubic (Fritsch-Carlson, SciPy PCHIP)."""

import numpy as np
from scipy.interpolate import PchipInterpolator

from src.dsp_math.curve_knots import CurveKnots
from src.dsp_math.i_curve_interpolator import ICurveInterpolator


class MonotoneSplineInterpolator(ICurveInterpolator):
    """Draws a smooth curve without overshoot between points; the safe default."""

    def m_draw(self, knots: CurveKnots, query_x: np.ndarray) -> np.ndarray:
        """Return the gain in dB at query_x, which lies between the end points."""
        try:
            return np.asarray(PchipInterpolator(knots.m_x, knots.m_y)(query_x), dtype=np.float64)
        except Exception as exc:
            raise RuntimeError("MonotoneSplineInterpolator.m_draw failed") from exc
        finally:
            pass
