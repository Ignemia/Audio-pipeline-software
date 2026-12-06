"""Analysis/synthesis window generation."""

import numpy as np


class WindowFactory:
    """Periodic window builders used by STFT processors."""

    @staticmethod
    def s_HannPeriodic(length: int) -> np.ndarray:
        """Periodic Hann window of the given length (DFT-even)."""
        try:
            if length <= 0:
                return np.empty(0, dtype=np.float64)
            return np.hanning(length + 1)[:-1]
        except Exception as exc:
            raise RuntimeError("WindowFactory.s_HannPeriodic failed") from exc
        finally:
            pass
