"""Uniform cubic B-spline with a mirrored phantom point of equal gain at each end."""

import numpy as np

from src.dsp_math.curve_knots import CurveKnots
from src.dsp_math.i_curve_interpolator import ICurveInterpolator


class BSplineInterpolator(ICurveInterpolator):
    """Uniform cubic B-spline with a mirrored phantom point of equal gain at each end."""

    SAMPLES_PER_SEGMENT: int = 256

    def m_evaluate(self, knots: CurveKnots, query_x: np.ndarray) -> np.ndarray:
        """Return the gain in dB at query_x, flat beyond the end points."""
        try:
            if len(knots.m_x) < 2:
                return knots.m_flat(query_x)
            query = np.clip(query_x, knots.m_x[0], knots.m_x[-1])
            x, y = knots.m_x, knots.m_y  # points: log2 Hz, dB
            # The points with one phantom point added at each end: px = log2 Hz, py = dB.
            px = np.concatenate([[2.0 * x[0] - x[1]], x, [2.0 * x[-1] - x[-2]]])
            py = np.concatenate([y[:1], y, y[-1:]])
            # t = position inside one segment, 0 at its start and 1 at its end.
            t = np.linspace(0.0, 1.0, self.SAMPLES_PER_SEGMENT + 1)
            basis = (
                np.stack(
                    [
                        (1.0 - t) ** 3,
                        3.0 * t**3 - 6.0 * t**2 + 4.0,
                        -3.0 * t**3 + 3.0 * t**2 + 3.0 * t + 1.0,
                        t**3,
                    ],
                    axis=1,
                )
                / 6.0
            )
            curve_x = np.concatenate([basis @ px[i : i + 4] for i in range(len(px) - 3)])
            curve_y = np.concatenate([basis @ py[i : i + 4] for i in range(len(py) - 3)])
            return np.interp(query, curve_x, curve_y)
        except Exception as exc:
            raise RuntimeError("BSplineInterpolator.m_evaluate failed") from exc
        finally:
            pass
