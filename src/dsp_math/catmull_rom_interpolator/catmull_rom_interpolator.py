"""Catmull-Rom: cubic Hermite with slopes across the neighbouring points."""

import numpy as np
from scipy.interpolate import CubicHermiteSpline

from src.dsp_math.curve_knots import CurveKnots
from src.dsp_math.i_curve_interpolator import ICurveInterpolator


class CatmullRomInterpolator(ICurveInterpolator):
    """Draws a smooth curve through the points; it may overshoot between them."""

    def m_draw(self, knots: CurveKnots, query_x: np.ndarray) -> np.ndarray:
        """Return the gain in dB at query_x, which lies between the end points."""
        try:
            x, y = knots.m_x, knots.m_y  # points: log2 Hz, dB
            secants = np.diff(y) / np.diff(x)
            inner = (y[2:] - y[:-2]) / (x[2:] - x[:-2])
            slopes = np.concatenate([secants[:1], inner, secants[-1:]])
            return np.asarray(CubicHermiteSpline(x, y, slopes)(query_x), dtype=np.float64)
        except Exception as exc:
            raise RuntimeError("CatmullRomInterpolator.m_draw failed") from exc
        finally:
            pass
