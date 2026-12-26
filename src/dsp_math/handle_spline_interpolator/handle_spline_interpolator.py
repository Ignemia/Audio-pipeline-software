"""Cubic Hermite with chosen slopes; untouched points use the monotone slopes."""

import numpy as np
from scipy.interpolate import CubicHermiteSpline, PchipInterpolator

from src.dsp_math.curve_knots import CurveKnots
from src.dsp_math.i_curve_interpolator import ICurveInterpolator


class HandleSplineInterpolator(ICurveInterpolator):
    """Cubic Hermite with chosen slopes; untouched points use the monotone slopes."""

    def m_evaluate(self, knots: CurveKnots, query_x: np.ndarray) -> np.ndarray:
        """Return the gain in dB at query_x, flat beyond the end points."""
        try:
            if len(knots.m_x) < 2:
                return knots.m_flat(query_x)
            query = np.clip(query_x, knots.m_x[0], knots.m_x[-1])
            x, y = knots.m_x, knots.m_y  # points: log2 Hz, dB
            automatic = PchipInterpolator(x, y).derivative()(x)
            slopes = np.where(knots.m_manual, knots.m_slopes, automatic)
            return np.asarray(CubicHermiteSpline(x, y, slopes)(query), dtype=np.float64)
        except Exception as exc:
            raise RuntimeError("HandleSplineInterpolator.m_evaluate failed") from exc
        finally:
            pass
