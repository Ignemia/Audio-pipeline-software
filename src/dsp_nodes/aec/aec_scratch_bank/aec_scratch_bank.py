"""Pre-allocated working buffers for EchoCancellationNode."""

import numpy as np

from src.dsp_math import ScratchBufferSet


class AecScratchBank(ScratchBufferSet):
    """Per-block work arrays of the echo canceller."""

    def __init__(self, capacity: int) -> None:
        """Allocate the working arrays for capacity samples."""
        try:
            super().__init__(capacity)
            cap = self.m_get_capacity()
            self.m_ref_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.m_mic_clean: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.m_out_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        except Exception as exc:
            raise RuntimeError("Failed to initialize AecScratchBank") from exc
        finally:
            pass
