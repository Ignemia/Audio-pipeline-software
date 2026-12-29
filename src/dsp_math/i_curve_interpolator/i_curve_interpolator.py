"""Interface of the equalizer curve interpolators."""

from abc import ABC, abstractmethod

import numpy as np

from src.dsp_math.curve_knots import CurveKnots


class ICurveInterpolator(ABC):
    """Draws a gain curve through the points; implement m_draw once per curve type."""

    MIN_POINTS: int = 2  # fewer points give a flat curve

    def m_evaluate(self, knots: CurveKnots, query_x: np.ndarray) -> np.ndarray:
        """Return the gain in dB at query_x, flat beyond the end points."""
        try:
            if len(knots.m_x) < self.MIN_POINTS:
                return knots.m_flat(query_x)
            return self.m_draw(knots, np.clip(query_x, knots.m_x[0], knots.m_x[-1]))
        except Exception as exc:
            raise RuntimeError(f"{type(self).__name__}.m_evaluate failed") from exc
        finally:
            pass

    @abstractmethod
    def m_draw(self, knots: CurveKnots, query_x: np.ndarray) -> np.ndarray:
        """Return the gain in dB at query_x; at least two points, query_x inside them."""
        ...
