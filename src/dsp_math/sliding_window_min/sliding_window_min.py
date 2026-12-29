"""Hybrid causal sliding window minimum (van Herk-Gil-Werman + Lemire O(1) deque)."""

from typing import Literal

import numpy as np
from scipy import ndimage

from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants
from src.dsp_math.scratch_buffer import ScratchBuffer


class SlidingWindowMin:
    """Exact causal sliding minimum over W samples via C block path and O(1) deque."""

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
            self.__m_idx: np.ndarray = np.empty(0, dtype=np.int64)
            self.__m_val: np.ndarray = np.empty(0, dtype=np.float64)
            self.__m_scalar_ring: np.ndarray = np.empty(0, dtype=np.float64)
            self.__m_ring_pos: int = 0
            self.__m_head: int = 0
            self.__m_tail: int = 0
            self.__m_count: int = 0
            self.__m_step: int = 0
            self.__m_last_was_scalar: bool = False
            self.m_configure(self.__m_window_len)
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

    def __m_deque_push(self, value: float) -> float:
        """Push value into Lemire monotonic deque and return current minimum."""
        try:
            window_len = self.__m_window_len
            step = self.__m_step
            expire_step = step - window_len
            while self.__m_count > 0 and int(self.__m_idx[self.__m_head]) <= expire_step:
                self.__m_head = (self.__m_head + 1) % window_len
                self.__m_count -= 1
            while self.__m_count > 0:
                back_pos = (self.__m_tail - 1) % window_len
                if float(self.__m_val[back_pos]) >= value:
                    self.__m_tail = back_pos
                    self.__m_count -= 1
                else:
                    break
            self.__m_idx[self.__m_tail] = step
            self.__m_val[self.__m_tail] = value
            self.__m_tail = (self.__m_tail + 1) % window_len
            self.__m_count += 1
            self.__m_step = step + 1
            return float(self.__m_val[self.__m_head])
        except Exception as exc:
            raise RuntimeError("SlidingWindowMin.__m_deque_push failed") from exc
        finally:
            pass

    def __m_seed_deque_from_hist(self) -> bool:
        """Seed monotonic deque from carried history tail."""
        try:
            self.__m_head = 0
            self.__m_tail = 0
            self.__m_count = 0
            self.__m_step = 0
            hist_len = self.__m_window_len - 1
            for i in range(hist_len):
                val = float(self.__m_hist[i])
                self.__m_scalar_ring[i] = val
                self.__m_deque_push(val)
            self.__m_ring_pos = 0
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_flush_scalar_ring_to_hist(self) -> bool:
        """Flush scalar ring back into history array before block processing."""
        try:
            hist_len = self.__m_window_len - 1
            if hist_len <= 0:
                return True
            pos = self.__m_ring_pos
            first = hist_len - pos
            np.copyto(self.__m_hist[:first], self.__m_scalar_ring[pos:hist_len])
            if pos > 0:
                np.copyto(self.__m_hist[first:hist_len], self.__m_scalar_ring[:pos])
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
            self.__m_scalar_ring = np.full(hist_len, self.HISTORY_FILL, dtype=np.float64)
            self.__m_idx = np.zeros(length, dtype=np.int64)
            self.__m_val = np.zeros(length, dtype=np.float64)
            self.__m_ensure_block_scratch(self.__m_capacity)
            return self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_push_and_min(self, value: float) -> float:
        """Push one scalar sample and return causal minimum over last W samples."""
        try:
            sample = float(value)
            if self.__m_window_len <= 1:
                return sample
            if not self.__m_last_was_scalar:
                self.__m_seed_deque_from_hist()
                self.__m_last_was_scalar = True
            hist_len = self.__m_window_len - 1
            self.__m_scalar_ring[self.__m_ring_pos] = sample
            self.__m_ring_pos = (self.__m_ring_pos + 1) % hist_len
            return self.__m_deque_push(sample)
        except Exception as exc:
            raise RuntimeError("SlidingWindowMin.m_push_and_min failed") from exc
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
            if self.__m_last_was_scalar:
                self.__m_flush_scalar_ring_to_hist()
                self.__m_last_was_scalar = False
            hist_len = window_len - 1
            total = hist_len + count
            self.__m_ensure_block_scratch(count)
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
        """Clear carried history and monotonic deque back to +inf sentinel state."""
        try:
            self.__m_hist.fill(self.HISTORY_FILL)
            self.__m_scalar_ring.fill(self.HISTORY_FILL)
            self.__m_ring_pos = 0
            self.__m_head = 0
            self.__m_tail = 0
            self.__m_count = 0
            self.__m_step = 0
            self.__m_last_was_scalar = False
            return True
        except Exception:
            return False
        finally:
            pass
