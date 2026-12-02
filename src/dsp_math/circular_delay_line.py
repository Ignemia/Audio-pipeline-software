"""Pre-allocated circular delay line."""


import numpy as np

from src.dsp_math.constants import DspConstants
from src.dsp_math.primitive_constants import DspPrimitiveConstants


class CircularDelayLine:
    """Pre-allocated circular ring delay buffer supporting bulk acoustic alignment."""

    def __init__(
        self,
        max_delay_samples: int = DspPrimitiveConstants.DEFAULT_MAX_DELAY_SAMPLES,
    ) -> None:
        self._max_delay: int = 0
        self._capacity: int = 0
        self._buf: np.ndarray = np.zeros(1, dtype=np.float32)
        self._write_pos: int = 0
        self.configure(max_delay_samples=max_delay_samples)

    def configure(self, max_delay_samples: int) -> bool:
        """Allocate circular storage covering max_delay_samples + block headroom."""
        clamped = max(1, int(max_delay_samples))
        self._max_delay = clamped
        self._capacity = clamped + DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY
        self._buf = np.zeros(self._capacity, dtype=np.float32)
        self._write_pos = 0
        return True

    def get_max_delay_samples(self) -> int:
        """Return maximum supported delay in samples."""
        return self._max_delay

    def reset(self) -> bool:
        """Zero out ring memory and reset cursor."""
        self._buf.fill(DspConstants.ZERO)
        self._write_pos = 0
        return True

    def write_and_read(self, src: np.ndarray, dst: np.ndarray, delay_samples: int) -> int:
        """Write src[:n] and copy delayed signal (by delay_samples) into dst[:n]."""
        n = int(src.shape[0])
        if n <= 0:
            return 0
        if self._capacity < self._max_delay + n:
            old_cap = self._capacity
            new_cap = self._max_delay + n + DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY
            grown = np.zeros(new_cap, dtype=np.float32)
            tail = min(old_cap, new_cap)
            for idx in range(tail):
                grown[idx] = self._buf[(self._write_pos - tail + idx) % old_cap]
            self._buf = grown
            self._capacity = new_cap
            self._write_pos = tail % new_cap

        # Write incoming block cleanly with wrap-around
        w_start = self._write_pos
        first = self._capacity - w_start
        if n <= first:
            self._buf[w_start : w_start + n] = src[:n]
        else:
            self._buf[w_start:] = src[:first]
            self._buf[: n - first] = src[first:n]

        d = max(0, min(self._max_delay, int(delay_samples)))
        r_start = (w_start - d) % self._capacity
        r_first = self._capacity - r_start
        if n <= r_first:
            np.copyto(dst[:n], self._buf[r_start : r_start + n], casting="unsafe")
        else:
            dst[:r_first] = self._buf[r_start:]
            dst[r_first:n] = self._buf[: n - r_first]

        self._write_pos = (w_start + n) % self._capacity
        return n
