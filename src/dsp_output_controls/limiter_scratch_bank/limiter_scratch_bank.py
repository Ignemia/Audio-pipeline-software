"""Pre-allocated working buffers for SafetyLimiter."""

from collections.abc import Mapping
from types import MappingProxyType
from typing import ClassVar

import numpy as np

from src.dsp_math import DspConstants, ScratchBufferSet


class LimiterScratchBank(ScratchBufferSet):
    """Holds and lazily grows pre-allocated SafetyLimiter per-block buffers."""

    FILLS: ClassVar[Mapping[str, float]] = MappingProxyType(
        {"m_gain_lin_buf": DspConstants.UNITY}
    )

    def __init__(self, capacity: int) -> None:
        """Allocate the working arrays for capacity samples."""
        try:
            super().__init__(capacity)
            cap = self.m_get_capacity()
            self.m_sanitized_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.m_delayed_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.m_peak_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
            self.m_out_peak_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
            self.m_peak_db_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
            self.m_ceil_db_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
            self.m_req_db_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
            self.m_min_db_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
            self.m_rel_db_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
            self.m_gain_db_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
            self.m_gain_lin_buf: np.ndarray = np.ones(cap, dtype=np.float32)
        except Exception as exc:
            raise RuntimeError("Failed to initialize LimiterScratchBank") from exc
        finally:
            pass
