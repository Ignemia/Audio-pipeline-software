"""Pre-allocated working buffers for SafetyLimiter."""

import numpy as np

from src.dsp_math import DspConstants, ScratchBuffer


class LimiterScratchBank:
    """Holds and lazily grows pre-allocated SafetyLimiter per-block buffers."""

    def __init__(self, capacity: int) -> None:
        """Allocate initial limiter working arrays for capacity samples."""
        try:
            capacity = max(1, capacity)
            self.__m_capacity: int = capacity
            self.m_sanitized_buf: np.ndarray = np.zeros(capacity, dtype=np.float32)
            self.m_delayed_buf: np.ndarray = np.zeros(capacity, dtype=np.float32)
            self.m_peak_buf: np.ndarray = np.zeros(capacity, dtype=np.float64)
            self.m_out_peak_buf: np.ndarray = np.zeros(capacity, dtype=np.float64)
            self.m_peak_db_buf: np.ndarray = np.zeros(capacity, dtype=np.float64)
            self.m_ceil_db_buf: np.ndarray = np.zeros(capacity, dtype=np.float64)
            self.m_req_db_buf: np.ndarray = np.zeros(capacity, dtype=np.float64)
            self.m_min_db_buf: np.ndarray = np.zeros(capacity, dtype=np.float64)
            self.m_rel_db_buf: np.ndarray = np.zeros(capacity, dtype=np.float64)
            self.m_gain_db_buf: np.ndarray = np.zeros(capacity, dtype=np.float64)
            self.m_gain_lin_buf: np.ndarray = np.ones(capacity, dtype=np.float32)
        except Exception as exc:
            raise RuntimeError("Failed to initialize LimiterScratchBank") from exc
        finally:
            pass

    def m_ensure(self, sample_count: int) -> bool:
        """Grow all scratch arrays when sample_count exceeds current allocation."""
        try:
            if sample_count <= self.m_sanitized_buf.shape[0]:
                return True
            capacity = max(sample_count, self.__m_capacity)
            self.m_sanitized_buf = ScratchBuffer.s_Ensure(self.m_sanitized_buf, capacity, fill=0.0)
            self.m_delayed_buf = ScratchBuffer.s_Ensure(self.m_delayed_buf, capacity, fill=0.0)
            self.m_peak_buf = ScratchBuffer.s_Ensure(self.m_peak_buf, capacity, fill=0.0)
            self.m_out_peak_buf = ScratchBuffer.s_Ensure(self.m_out_peak_buf, capacity, fill=0.0)
            self.m_peak_db_buf = ScratchBuffer.s_Ensure(self.m_peak_db_buf, capacity, fill=0.0)
            self.m_ceil_db_buf = ScratchBuffer.s_Ensure(self.m_ceil_db_buf, capacity, fill=0.0)
            self.m_req_db_buf = ScratchBuffer.s_Ensure(self.m_req_db_buf, capacity, fill=0.0)
            self.m_min_db_buf = ScratchBuffer.s_Ensure(self.m_min_db_buf, capacity, fill=0.0)
            self.m_rel_db_buf = ScratchBuffer.s_Ensure(self.m_rel_db_buf, capacity, fill=0.0)
            self.m_gain_db_buf = ScratchBuffer.s_Ensure(self.m_gain_db_buf, capacity, fill=0.0)
            self.m_gain_lin_buf = ScratchBuffer.s_Ensure(
                self.m_gain_lin_buf, capacity, fill=DspConstants.UNITY
            )
            return True
        except Exception:
            return False
        finally:
            pass
