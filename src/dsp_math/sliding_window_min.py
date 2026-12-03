"""Hybrid causal sliding window minimum (van Herk-Gil-Werman block + Lemire O(1) deque).

References:
- [DP-5] van Herk (1992) & Gil & Werman (1993), ``scipy.ndimage.minimum_filter1d``
- [DP-6] Lemire (2006), Streaming Maximum-Minimum Filter Using <= 3 Comparisons
- ``docs/dsp_research/dynamics_primitives.md``
"""

from typing import Literal

import numpy as np
from scipy import ndimage

from src.dsp_math.primitive_constants import DspPrimitiveConstants
from src.dsp_math.scratch_buffer import ScratchBuffer


class SlidingWindowMin:
    """Exact causal sliding minimum over W samples via C block path and O(1) monotonic deque."""

    MIN_WINDOW_LEN: int = 1
    MODE_NEAREST: Literal["nearest"] = "nearest"
    HISTORY_FILL: float = float("inf")

    def __init__(
        self,
        window_len: int = MIN_WINDOW_LEN,
        capacity: int = DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY,
    ) -> None:
        self._window_len: int = max(self.MIN_WINDOW_LEN, window_len)
        self._capacity: int = max(1, capacity)
        self._hist: np.ndarray = np.empty(0, dtype=np.float64)
        self._work: np.ndarray = np.empty(0, dtype=np.float64)
        self._min_out: np.ndarray = np.empty(0, dtype=np.float64)
        self._idx: np.ndarray = np.empty(0, dtype=np.int64)
        self._val: np.ndarray = np.empty(0, dtype=np.float64)
        self._scalar_ring: np.ndarray = np.empty(0, dtype=np.float64)
        self._ring_pos: int = 0
        self._head: int = 0
        self._tail: int = 0
        self._count: int = 0
        self._step: int = 0
        self._last_was_scalar: bool = False
        self.configure(self._window_len)

    def _ensure_block_scratch(self, count: int) -> bool:
        hist_len = max(0, self._window_len - 1)
        needed = hist_len + max(count, self._capacity)
        self._work = ScratchBuffer.ensure(self._work, needed, fill=0.0)
        self._min_out = ScratchBuffer.ensure(self._min_out, needed, fill=0.0)
        return True

    def _deque_push(self, value: float) -> float:
        w = self._window_len
        step = self._step
        expire_step = step - w
        while self._count > 0 and int(self._idx[self._head]) <= expire_step:
            self._head = (self._head + 1) % w
            self._count -= 1
        while self._count > 0:
            back_pos = (self._tail - 1) % w
            if float(self._val[back_pos]) >= value:
                self._tail = back_pos
                self._count -= 1
            else:
                break
        self._idx[self._tail] = step
        self._val[self._tail] = value
        self._tail = (self._tail + 1) % w
        self._count += 1
        self._step = step + 1
        return float(self._val[self._head])

    def _seed_deque_from_hist(self) -> bool:
        self._head = 0
        self._tail = 0
        self._count = 0
        self._step = 0
        hist_len = self._window_len - 1
        for i in range(hist_len):
            val = float(self._hist[i])
            self._scalar_ring[i] = val
            self._deque_push(val)
        self._ring_pos = 0
        return True

    def _flush_scalar_ring_to_hist(self) -> bool:
        hist_len = self._window_len - 1
        if hist_len <= 0:
            return True
        pos = self._ring_pos
        first = hist_len - pos
        np.copyto(self._hist[:first], self._scalar_ring[pos:hist_len])
        if pos > 0:
            np.copyto(self._hist[first:hist_len], self._scalar_ring[:pos])
        return True

    def configure(self, window_len: int) -> bool:
        """Configure window length W >= 1, pre-allocate storage, and reset state."""
        w = max(self.MIN_WINDOW_LEN, window_len)
        self._window_len = w
        hist_len = max(0, w - 1)
        self._hist = np.full(hist_len, self.HISTORY_FILL, dtype=np.float64)
        self._scalar_ring = np.full(hist_len, self.HISTORY_FILL, dtype=np.float64)
        self._idx = np.zeros(w, dtype=np.int64)
        self._val = np.zeros(w, dtype=np.float64)
        self._ensure_block_scratch(self._capacity)
        return self.reset()

    def push_and_min(self, value: float) -> float:
        """Push one scalar sample and return causal minimum over the last W samples."""
        v = float(value)
        if self._window_len <= 1:
            return v
        if not self._last_was_scalar:
            self._seed_deque_from_hist()
            self._last_was_scalar = True
        hist_len = self._window_len - 1
        self._scalar_ring[self._ring_pos] = v
        self._ring_pos = (self._ring_pos + 1) % hist_len
        return self._deque_push(v)

    def process_block_into(self, src: np.ndarray, dst: np.ndarray, count: int) -> int:
        """Compute exact causal sliding minimum of src[:count] into dst[:count]."""
        if count <= 0:
            return 0
        w = self._window_len
        if w <= 1:
            np.copyto(dst[:count], src[:count], casting="unsafe")
            return count
        if self._last_was_scalar:
            self._flush_scalar_ring_to_hist()
            self._last_was_scalar = False
        hist_len = w - 1
        total = hist_len + count
        self._ensure_block_scratch(count)
        work = self._work[:total]
        out = self._min_out[:total]
        np.copyto(work[:hist_len], self._hist)
        np.copyto(work[hist_len:total], src[:count], casting="unsafe")
        ndimage.minimum_filter1d(work, size=w, mode=self.MODE_NEAREST, output=out)
        half_w = w // 2
        np.copyto(dst[:count], out[half_w : half_w + count], casting="unsafe")
        np.copyto(self._hist, work[count : count + hist_len])
        return count

    def get_window_len(self) -> int:
        """Return configured causal window length W."""
        return self._window_len

    def reset(self) -> bool:
        """Clear carried history and monotonic deque back to +inf sentinel state."""
        if self._hist.shape[0] > 0:
            self._hist.fill(self.HISTORY_FILL)
            self._scalar_ring.fill(self.HISTORY_FILL)
        self._ring_pos = 0
        self._head = 0
        self._tail = 0
        self._count = 0
        self._step = 0
        self._last_was_scalar = False
        return True
