"""One way of drawing a curve through points."""

from abc import ABC, abstractmethod

import numpy as np

from src.dsp_math.curve_knots import CurveKnots


class ICurveInterpolator(ABC):
    """One way of drawing a curve through points."""

    @abstractmethod
    def m_evaluate(self, knots: CurveKnots, query_x: np.ndarray) -> np.ndarray:
        """Return the gain in dB at query_x."""
        ...
