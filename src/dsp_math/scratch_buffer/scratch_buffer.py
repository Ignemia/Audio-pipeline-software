"""Single implementation of pre-allocated scratch array growth."""

import numpy as np

from src.dsp_core import DspEventCode, DspLog
from src.dsp_math.dsp_constants import DspConstants


class ScratchBuffer:
    """Grows pre-allocated working arrays only when a block exceeds capacity."""

    LOG_SLOT: int = DspLog.s_RegisterComponent("scratch")

    @staticmethod
    def s_Ensure(
        array: np.ndarray,
        length: int,
        fill: float = DspConstants.ZERO,
    ) -> np.ndarray:
        """Return array unchanged when it holds >= length samples, else a new one.

        Growing throws the content away: the new array holds fill only. Use s_GrowKeeping for a
        buffer that carries history. Raises without an array or for a negative length.
        """
        try:
            if array is None or length < 0:
                raise ValueError(f"no array or negative length {length}")
            if array.shape[0] >= length:
                return array
            if array.shape[0] > 0:
                DspLog.s_RtEvent(
                    DspEventCode.SCRATCH_REALLOCATED,
                    ScratchBuffer.LOG_SLOT,
                    float(array.shape[0]),
                    float(length),
                )
            return np.full(length, fill, dtype=array.dtype)
        except Exception as exc:
            raise RuntimeError("ScratchBuffer.s_Ensure failed") from exc
        finally:
            pass

    @staticmethod
    def s_EnsureSteps(array: np.ndarray, length: int) -> np.ndarray:
        """Like s_Ensure for an array that counts 1, 2, 3 and so on; start with an empty one."""
        try:
            steps = ScratchBuffer.s_Ensure(array, length)
            if steps is not array:
                steps[:] = np.arange(1, length + 1, dtype=steps.dtype)
            return steps
        except Exception as exc:
            raise RuntimeError("ScratchBuffer.s_EnsureSteps failed") from exc
        finally:
            pass

    @staticmethod
    def s_GrowKeeping(array: np.ndarray, length: int, used: int) -> np.ndarray:
        """Like s_Ensure, but a new array starts with array[:used]; the rest is zero.

        Raises when used is not within array.
        """
        try:
            if array is None or not 0 <= used <= array.shape[0]:
                raise ValueError(f"used {used} is not within the array")
            grown = ScratchBuffer.s_Ensure(array, length)
            if grown is not array:
                grown[:used] = array[:used]
            return grown
        except Exception as exc:
            raise RuntimeError("ScratchBuffer.s_GrowKeeping failed") from exc
        finally:
            pass
