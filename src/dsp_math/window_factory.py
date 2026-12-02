"""Analysis/synthesis window generation."""

import numpy as np


class WindowFactory:
    """Periodic window builders used by STFT processors."""

    @classmethod
    def hann_periodic(cls, length: int) -> np.ndarray:
        """Periodic Hann window of the given length (DFT-even)."""
        return np.hanning(length + 1)[:-1]
