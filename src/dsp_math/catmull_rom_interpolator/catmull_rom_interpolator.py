"""Catmull-Rom: cubic Hermite with slopes across the neighbouring points."""

import numpy as np
from scipy.interpolate import CubicHermiteSpline

from src.dsp_math.curve_knots import CurveKnots
from src.dsp_math.i_curve_interpolator import ICurveInterpolator


class CatmullRomInterpolator(ICurveInterpolator):
    """Draws a smooth curve through the points; it may overshoot between them."""

    def m_evaluate(self, knots: CurveKnots, query_x: np.ndarray) -> np.ndarray:
        """Return the gain in dB at query_x, flat beyond the end points."""
        try:
            if len(knots.m_x) < 2:
                return knots.m_flat(query_x)
            query = np.clip(query_x, knots.m_x[0], knots.m_x[-1])
            x, y = knots.m_x, knots.m_y  # points: log2 Hz, dB
            secants = np.diff(y) / np.diff(x)
            inner = (y[2:] - y[:-2]) / (x[2:] - x[:-2])
            slopes = np.concatenate([secants[:1], inner, secants[-1:]])
            return np.asarray(CubicHermiteSpline(x, y, slopes)(query), dtype=np.float64)
        except Exception as exc:
            raise RuntimeError("CatmullRomInterpolator.m_evaluate failed") from exc
        finally:
            pass
