"""Pre-allocated working buffers for CompressorNode."""

from collections.abc import Mapping
from types import MappingProxyType
from typing import ClassVar

import numpy as np

from src.dsp_math import DspConstants, ScratchBufferSet


class CompressorScratchBank(ScratchBufferSet):
    """Per-block work arrays of the compressor."""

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
            self.m_old_delay_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.m_sc_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.m_down_db_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
            self.m_up_db_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
            self.m_gr_target_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
            self.m_up_target_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
            self.m_gr_smooth_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
            self.m_up_smooth_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
            self.m_mk_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
            self.m_total_gain_db_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
            self.m_gain_lin_buf: np.ndarray = np.ones(cap, dtype=np.float32)
            self.m_out_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.m_gc_tmp_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
            self.m_gc_mask: np.ndarray = np.zeros(cap, dtype=np.bool_)
        except Exception as exc:
            raise RuntimeError("Failed to initialize CompressorScratchBank") from exc
        finally:
            pass
