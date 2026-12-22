# ruff: noqa: ARG002, ARG004  (M14 contract skeleton; removed with the implementation)
"""Monotone piecewise cubic (PCHIP)."""

import numpy as np

from src.dsp_math.curve_knots import CurveKnots
from src.dsp_math.i_curve_interpolator import ICurveInterpolator


class MonotoneSplineInterpolator(ICurveInterpolator):
    """Monotone piecewise cubic (PCHIP)."""

    def m_evaluate(self, knots: CurveKnots, query_x: np.ndarray) -> np.ndarray:
        """Return the gain in dB at query_x."""
        try:
            return np.full(np.shape(query_x), np.nan)
        except Exception:
            return np.full(np.shape(query_x), np.nan)
        finally:
            pass
