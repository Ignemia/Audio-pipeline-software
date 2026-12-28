"""Interpolator with straight lines between the curve points."""

import numpy as np

from src.dsp_math.curve_knots import CurveKnots
from src.dsp_math.i_curve_interpolator import ICurveInterpolator


class PolylineInterpolator(ICurveInterpolator):
    """Joins neighbouring points with straight lines; use for a curve with corners."""

    def m_evaluate(self, knots: CurveKnots, query_x: np.ndarray) -> np.ndarray:
        """Return the gain in dB at query_x, flat beyond the end points."""
        try:
            if len(knots.m_x) < 2:
                return knots.m_flat(query_x)
            query = np.clip(query_x, knots.m_x[0], knots.m_x[-1])
            return np.interp(query, knots.m_x, knots.m_y)
        except Exception as exc:
            raise RuntimeError("PolylineInterpolator.m_evaluate failed") from exc
        finally:
            pass
