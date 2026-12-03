"""Single implementation of the one-pole exponential blend used by every smoothing site."""

from typing import overload

import numpy as np

from src.dsp_math.constants import DspConstants


class OnePoleSmoother:
    """Stateless one-pole blend: y = alpha * previous + (1 - alpha) * new, for scalars and arrays.
    """

    @overload
    @classmethod
    def blend(cls, previous: float, new: float, alpha: float) -> float: ...

    @overload
    @classmethod
    def blend(
        cls,
        previous: np.ndarray,
        new: np.ndarray | float,
        alpha: np.ndarray | float,
    ) -> np.ndarray: ...

    @classmethod
    def blend(
        cls,
        previous: float | np.ndarray,
        new: float | np.ndarray,
        alpha: float | np.ndarray,
    ) -> float | np.ndarray:
        """Return alpha * previous + (1 - alpha) * new with the same operation order as the legacy
        inline code.
        """
        return alpha * previous + (DspConstants.UNITY - alpha) * new
