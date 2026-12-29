"""Interpolator with straight lines between the curve points."""

import numpy as np

from src.dsp_math.curve_knots import CurveKnots
from src.dsp_math.i_curve_interpolator import ICurveInterpolator


class PolylineInterpolator(ICurveInterpolator):
    """Joins neighbouring points with straight lines; use for a curve with corners."""

    def m_draw(self, knots: CurveKnots, query_x: np.ndarray) -> np.ndarray:
        """Return the gain in dB at query_x, which lies between the end points."""
        try:
            return np.interp(query_x, knots.m_x, knots.m_y)
        except Exception as exc:
            raise RuntimeError("PolylineInterpolator.m_draw failed") from exc
        finally:
            pass
