"""Curve points: x = log2 Hz, y = dB, slopes and manual flags."""

from dataclasses import dataclass

import numpy as np
from scipy.interpolate import PchipInterpolator


@dataclass(frozen=True)
class CurveKnots:
    """Holds the points a gain curve is drawn through; pass it to an interpolator."""

    m_x: np.ndarray
    m_y: np.ndarray
    m_slopes: np.ndarray
    m_manual: np.ndarray

    def m_monotone_slopes(self) -> np.ndarray:
        """Return the slope of the monotone spline (PCHIP) at every point, in dB per octave."""
        try:
            return PchipInterpolator(self.m_x, self.m_y).derivative()(self.m_x)
        except Exception as exc:
            raise RuntimeError("CurveKnots.m_monotone_slopes failed") from exc
        finally:
            pass

    def m_flat(self, query_x: np.ndarray) -> np.ndarray:
        """Level for fewer than two points: the single gain, or 0 dB without any."""
        try:
            level = float(self.m_y[0]) if len(self.m_y) else 0.0
            return np.full(np.shape(query_x), level)
        except Exception as exc:
            raise RuntimeError("CurveKnots.m_flat failed") from exc
        finally:
            pass
