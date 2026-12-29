"""Pre-allocated working buffers for NoiseGateNode."""

import numpy as np

from src.dsp_math import ScratchBufferSet


class GateScratchBank(ScratchBufferSet):
    """Per-block work arrays of the noise gate."""

    def __init__(self, capacity: int) -> None:
        """Allocate the working arrays for capacity samples."""
        try:
            super().__init__(capacity)
            cap = self.m_get_capacity()
            self.m_sanitized_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.m_sc_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.m_env_db_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.m_floor_db_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.m_gain_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.m_out_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.m_delayed_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        except Exception as exc:
            raise RuntimeError("Failed to initialize GateScratchBank") from exc
        finally:
            pass
