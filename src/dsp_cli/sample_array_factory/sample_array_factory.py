"""Creates contiguous float32 arrays for clips."""

import numpy as np


class SampleArrayFactory:
    """Creates contiguous float32 arrays for clips."""

    @staticmethod
    def s_Zeros(length: int) -> np.ndarray:
        """Return a zeroed float32 vector."""
        try:
            if length < 0:
                return np.zeros(0, dtype=np.float32)
            return np.zeros(length, dtype=np.float32)
        except Exception as exc:
            raise RuntimeError("SampleArrayFactory.s_Zeros failed") from exc
        finally:
            pass

