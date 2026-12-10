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
        """Return array unchanged when it holds >= length samples, else allocate."""
        try:
            if array is None or length < 0:
                return np.empty(0, dtype=np.float32)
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
