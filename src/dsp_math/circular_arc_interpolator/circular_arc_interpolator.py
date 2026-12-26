"""Two circular arcs per segment joined without a corner (biarc, equal tangent lengths)."""

import numpy as np
from scipy.interpolate import PchipInterpolator

from src.dsp_math.curve_knots import CurveKnots
from src.dsp_math.i_curve_interpolator import ICurveInterpolator


class CircularArcInterpolator(ICurveInterpolator):
    """Circles are drawn at a vertical scale steep enough that no arc turns back."""

    MIN_DB_PER_OCTAVE: float = 18.0
    SLOPE_HEADROOM: float = 2.0
    PARALLEL_LIMIT: float = 1e-12

    def m_evaluate(self, knots: CurveKnots, query_x: np.ndarray) -> np.ndarray:
        """Return the gain in dB at query_x, flat beyond the end points."""
        try:
            if len(knots.m_x) < 2:
                return knots.m_flat(query_x)
            x, y = knots.m_x, knots.m_y  # points: log2 Hz, dB
            query = np.clip(query_x, x[0], x[-1])
            slopes = PchipInterpolator(x, y).derivative()(x)
            out = np.full(query.shape, float(y[-1]))
            segment = np.clip(np.searchsorted(x, query, side="right") - 1, 0, len(x) - 2)
            for i in range(len(x) - 1):
                mask = segment == i
                if np.any(mask):
                    out[mask] = self.__m_segment(
                        x[i : i + 2], y[i : i + 2], slopes[i : i + 2], query[mask]
                    )
            return out
        except Exception as exc:
            raise RuntimeError("CircularArcInterpolator.m_evaluate failed") from exc
        finally:
            pass

    def __m_segment(
        self, x: np.ndarray, y: np.ndarray, slopes: np.ndarray, query: np.ndarray
    ) -> np.ndarray:
        """Evaluate the biarc of one segment: x = log2 Hz, y = dB and slopes at its two ends."""
        try:
            secant = (y[1] - y[0]) / (x[1] - x[0])
            steepest = max(abs(secant), abs(slopes[0]), abs(slopes[1]))
            unit = max(self.MIN_DB_PER_OCTAVE, self.SLOPE_HEADROOM * steepest)
            start = np.array([x[0], y[0] / unit])
            end = np.array([x[1], y[1] / unit])
            start_tangent, end_tangent = (
                np.array([1.0, slope / unit]) / np.hypot(1.0, slope / unit) for slope in slopes
            )
            chord = end - start
            along = float(chord @ (start_tangent + end_tangent))
            spread = 2.0 * (1.0 - float(start_tangent @ end_tangent))
            if spread > self.PARALLEL_LIMIT:
                length = (np.sqrt(along**2 + spread * float(chord @ chord)) - along) / spread
            else:
                length = float(chord @ chord) / (4.0 * float(chord @ end_tangent))
            joint = 0.5 * (start + end + length * (start_tangent - end_tangent))
            first = self.__m_arc(start, start_tangent, joint, query)
            second = self.__m_arc(end, end_tangent, joint, query)
            return unit * np.where(query <= joint[0], first, second)
        except Exception as exc:
            raise RuntimeError("CircularArcInterpolator segment failed") from exc
        finally:
            pass

    def __m_arc(
        self, anchor: np.ndarray, tangent: np.ndarray, other: np.ndarray, query: np.ndarray
    ) -> np.ndarray:
        """y on the circle touching tangent at anchor and passing other (stable for lines)."""
        try:
            normal = np.array([-tangent[1], tangent[0]])
            reach = other - anchor
            curvature = 2.0 * float(reach @ normal) / float(reach @ reach)
            dx = query - anchor[0]
            part = curvature * dx**2 - 2.0 * normal[0] * dx
            root = np.sqrt(np.maximum(normal[1] ** 2 - curvature * part, 0.0))
            return anchor[1] + part / (normal[1] + root)
        except Exception as exc:
            raise RuntimeError("CircularArcInterpolator arc failed") from exc
        finally:
            pass
