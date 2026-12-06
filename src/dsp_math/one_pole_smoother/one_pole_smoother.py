"""Single implementation of the one-pole exponential blend."""

from typing import overload

import numpy as np

from src.dsp_math.dsp_constants import DspConstants


class OnePoleSmoother:
    """Stateless one-pole blend: y = alpha * previous + (1 - alpha) * new."""

    @overload
    @staticmethod
    def s_Blend(previous: float, new: float, alpha: float) -> float: ...

    @overload
    @staticmethod
    def s_Blend(
        previous: np.ndarray,
        new: np.ndarray | float,
        alpha: np.ndarray | float,
    ) -> np.ndarray: ...

    @staticmethod
    def s_Blend(
        previous: float | np.ndarray,
        new: float | np.ndarray,
        alpha: float | np.ndarray,
    ) -> float | np.ndarray:
        """Return alpha * previous + (1 - alpha) * new."""
        try:
            return alpha * previous + (DspConstants.UNITY - alpha) * new
        except Exception as exc:
            raise RuntimeError("OnePoleSmoother.s_Blend failed") from exc
        finally:
            pass
