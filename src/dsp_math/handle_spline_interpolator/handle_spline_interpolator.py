"""Cubic Hermite with chosen slopes; untouched points use the monotone slopes."""

import numpy as np
from scipy.interpolate import CubicHermiteSpline

from src.dsp_math.curve_knots import CurveKnots
from src.dsp_math.i_curve_interpolator import ICurveInterpolator


class HandleSplineInterpolator(ICurveInterpolator):
    """Draws a smooth curve that follows the slopes the user set on the points."""

    def m_draw(self, knots: CurveKnots, query_x: np.ndarray) -> np.ndarray:
        """Return the gain in dB at query_x, which lies between the end points."""
        try:
            x, y = knots.m_x, knots.m_y  # points: log2 Hz, dB
            slopes = np.where(knots.m_manual, knots.m_slopes, knots.m_monotone_slopes())
            return np.asarray(CubicHermiteSpline(x, y, slopes)(query_x), dtype=np.float64)
        except Exception as exc:
            raise RuntimeError("HandleSplineInterpolator.m_draw failed") from exc
        finally:
            pass
