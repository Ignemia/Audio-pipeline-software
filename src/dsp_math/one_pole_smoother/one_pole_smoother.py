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

    @staticmethod
    def s_BlendInto(
        state: np.ndarray, new: np.ndarray, alpha: float | np.ndarray, work: np.ndarray
    ) -> bool:
        """Set state to alpha * state + (1 - alpha) * new; work is a spare array of that shape.

        The same values as s_Blend, without a new array.
        """
        try:
            if isinstance(alpha, np.ndarray):
                np.subtract(DspConstants.UNITY, alpha, out=work)
                np.multiply(work, new, out=work)
            else:
                np.multiply(new, DspConstants.UNITY - alpha, out=work)
            np.multiply(state, alpha, out=state)
            np.add(state, work, out=state)
            return True
        except Exception as exc:
            raise RuntimeError("OnePoleSmoother.s_BlendInto failed") from exc
        finally:
            pass

    @overload
    @staticmethod
    def s_BlendRiseFall(
        previous: float,
        new: float,
        rising: float,
        falling: float,
        tie_rises: bool = False,
    ) -> float: ...

    @overload
    @staticmethod
    def s_BlendRiseFall(
        previous: np.ndarray,
        new: np.ndarray,
        rising: float | np.floating,
        falling: float | np.floating,
        tie_rises: bool = False,
    ) -> np.ndarray: ...

    @staticmethod
    def s_BlendRiseFall(
        previous: float | np.ndarray,
        new: float | np.ndarray,
        rising: float | np.floating,
        falling: float | np.floating,
        tie_rises: bool = False,
    ) -> float | np.ndarray:
        """Blend with alpha rising while new is above previous, else with alpha falling.

        tie_rises: a new value equal to the previous one counts as rising. For arrays the
        choice is made per element and the alphas keep their NumPy type.
        """
        try:
            if isinstance(previous, np.ndarray):
                above = new >= previous if tie_rises else new > previous
                return OnePoleSmoother.s_Blend(previous, new, np.where(above, rising, falling))
            is_rising = bool(new >= previous) if tie_rises else bool(new > previous)
            return OnePoleSmoother.s_Blend(
                float(previous), float(new), float(rising if is_rising else falling)
            )
        except Exception as exc:
            raise RuntimeError("OnePoleSmoother.s_BlendRiseFall failed") from exc
        finally:
            pass
