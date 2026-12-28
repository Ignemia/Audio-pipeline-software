"""Interface of the equalizer curve interpolators."""

from abc import ABC, abstractmethod

import numpy as np

from src.dsp_math.curve_knots import CurveKnots


class ICurveInterpolator(ABC):
    """Draws a gain curve through the points; implement one per curve type."""

    @abstractmethod
    def m_evaluate(self, knots: CurveKnots, query_x: np.ndarray) -> np.ndarray:
        """Return the gain in dB at query_x."""
        ...
