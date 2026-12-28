"""Monotone piecewise cubic (Fritsch-Carlson, SciPy PCHIP)."""

import numpy as np
from scipy.interpolate import PchipInterpolator

from src.dsp_math.curve_knots import CurveKnots
from src.dsp_math.i_curve_interpolator import ICurveInterpolator


class MonotoneSplineInterpolator(ICurveInterpolator):
    """Draws a smooth curve without overshoot between points; the safe default."""

    def m_evaluate(self, knots: CurveKnots, query_x: np.ndarray) -> np.ndarray:
        """Return the gain in dB at query_x, flat beyond the end points."""
        try:
            if len(knots.m_x) < 2:
                return knots.m_flat(query_x)
            query = np.clip(query_x, knots.m_x[0], knots.m_x[-1])
            return np.asarray(PchipInterpolator(knots.m_x, knots.m_y)(query), dtype=np.float64)
        except Exception as exc:
            raise RuntimeError("MonotoneSplineInterpolator.m_evaluate failed") from exc
        finally:
            pass
