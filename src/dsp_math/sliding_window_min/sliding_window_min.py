"""Causal sliding window minimum over sample blocks (van Herk-Gil-Werman)."""

from typing import Literal

import numpy as np
from scipy import ndimage

from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants
from src.dsp_math.scratch_buffer import ScratchBuffer


class SlidingWindowMin:
    """Exact causal sliding minimum over W samples via the C block filter."""

    MIN_WINDOW_LEN: int = 1
    MODE_NEAREST: Literal["nearest"] = "nearest"
    HISTORY_FILL: float = float("inf")

    def __init__(
        self,
        window_len: int = MIN_WINDOW_LEN,
        capacity: int = DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY,
    ) -> None:
        """Initialize sliding window minimum buffers."""
        try:
            self.__m_window_len: int = max(self.MIN_WINDOW_LEN, window_len)
            self.__m_capacity: int = max(1, capacity)
            self.__m_hist: np.ndarray = np.empty(0, dtype=np.float64)
            self.__m_work: np.ndarray = np.empty(0, dtype=np.float64)
            self.__m_min_out: np.ndarray = np.empty(0, dtype=np.float64)
            if not self.m_configure(self.__m_window_len):
                raise ValueError(f"Invalid window length {window_len}")
        except Exception as exc:
            raise RuntimeError("Failed to initialize SlidingWindowMin") from exc
        finally:
            pass

    def __m_ensure_block_scratch(self, count: int) -> bool:
        """Grow block scratch arrays when needed."""
        try:
            hist_len = max(0, self.__m_window_len - 1)
            needed = hist_len + max(count, self.__m_capacity)
            self.__m_work = ScratchBuffer.s_Ensure(self.__m_work, needed, fill=0.0)
            self.__m_min_out = ScratchBuffer.s_Ensure(self.__m_min_out, needed, fill=0.0)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_configure(self, window_len: int) -> bool:
        """Configure window length W >= 1, pre-allocate storage, and reset state."""
        try:
            length = max(self.MIN_WINDOW_LEN, window_len)
            self.__m_window_len = length
            hist_len = max(0, length - 1)
            self.__m_hist = np.full(hist_len, self.HISTORY_FILL, dtype=np.float64)
            if not self.__m_ensure_block_scratch(self.__m_capacity):
                return False
            return self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_process_block_into(self, src: np.ndarray, dst: np.ndarray, count: int) -> int:
        """Compute exact causal sliding minimum of src[:count] into dst[:count]."""
        try:
            if src is None or dst is None or count <= 0:
                return 0
            window_len = self.__m_window_len
            if window_len <= 1:
                np.copyto(dst[:count], src[:count], casting="unsafe")
                return count
            hist_len = window_len - 1
            total = hist_len + count
            if not self.__m_ensure_block_scratch(count):
                raise RuntimeError("scratch buffers cannot be grown")
            work = self.__m_work[:total]
            out = self.__m_min_out[:total]
            np.copyto(work[:hist_len], self.__m_hist)
            np.copyto(work[hist_len:total], src[:count], casting="unsafe")
            ndimage.minimum_filter1d(work, size=window_len, mode=self.MODE_NEAREST, output=out)
            half_w = window_len // 2
            np.copyto(dst[:count], out[half_w : half_w + count], casting="unsafe")
            np.copyto(self.__m_hist, work[count : count + hist_len])
            return count
        except Exception as exc:
            raise RuntimeError("SlidingWindowMin.m_process_block_into failed") from exc
        finally:
            pass

    def m_get_window_len(self) -> int:
        """Return configured causal window length W."""
        try:
            return self.__m_window_len
        except Exception:
            return self.MIN_WINDOW_LEN
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear the carried history back to the +inf sentinel state."""
        try:
            self.__m_hist.fill(self.HISTORY_FILL)
            return True
        except Exception:
            return False
        finally:
            pass
