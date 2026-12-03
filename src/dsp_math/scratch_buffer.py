"""Single implementation of pre-allocated scratch array growth."""

import numpy as np

from src.dsp_math.constants import DspConstants


class ScratchBuffer:
    """Grows pre-allocated working arrays; growth happens only when a block exceeds current
    capacity.
    """

    @classmethod
    def ensure(cls, array: np.ndarray, length: int, fill: float = DspConstants.ZERO) -> np.ndarray:
        """Return array unchanged when it already holds length samples, else a new array of the same
        dtype.
        """
        if array.shape[0] >= length:
            return array
        return np.full(length, fill, dtype=array.dtype)
