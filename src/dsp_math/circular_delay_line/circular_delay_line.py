"""Pre-allocated circular delay line."""

import numpy as np

from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants


class CircularDelayLine:
    """Pre-allocated circular ring delay buffer supporting bulk acoustic alignment."""

    def __init__(
        self,
        max_delay_samples: int,
    ) -> None:
        """Initialize circular delay ring buffer."""
        try:
            self.__m_max_delay: int = 0
            self.__m_capacity: int = 0
            self.__m_buf: np.ndarray = np.zeros(1, dtype=np.float32)
            self.__m_write_pos: int = 0
            if not self.m_configure(max_delay_samples=max_delay_samples):
                raise ValueError(f"Invalid maximum delay {max_delay_samples}")
        except Exception as exc:
            raise RuntimeError("Failed to initialize CircularDelayLine") from exc
        finally:
            pass

    def m_configure(
        self,
        max_delay_samples: int,
        block_samples: int = DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY,
    ) -> bool:
        """Allocate circular storage covering max_delay_samples + block_samples.

        Blocks of up to block_samples never make m_write_and_read grow the storage.
        """
        try:
            clamped = max(1, max_delay_samples)
            self.__m_max_delay = clamped
            self.__m_capacity = clamped + max(1, block_samples)
            self.__m_buf = np.zeros(self.__m_capacity, dtype=np.float32)
            self.__m_write_pos = 0
            return True
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Zero out ring memory and reset cursor."""
        try:
            self.__m_buf.fill(DspConstants.ZERO)
            self.__m_write_pos = 0
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_grow(self, block_len: int) -> bool:
        """Grow the storage when a block no longer fits beside the longest delay."""
        try:
            if self.__m_capacity >= self.__m_max_delay + block_len:
                return True
            old_cap = self.__m_capacity
            new_cap = (
                self.__m_max_delay
                + block_len
                + DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY
            )
            grown = np.zeros(new_cap, dtype=np.float32)
            tail = min(old_cap, new_cap)
            for idx in range(tail):
                grown[idx] = self.__m_buf[(self.__m_write_pos - tail + idx) % old_cap]
            self.__m_buf = grown
            self.__m_capacity = new_cap
            self.__m_write_pos = tail % new_cap
            return True
        except Exception as exc:
            raise RuntimeError("CircularDelayLine.__m_grow failed") from exc
        finally:
            pass

    def __m_write(self, src: np.ndarray, block_len: int) -> bool:
        """Append the block at the write cursor, around the end of the ring."""
        try:
            w_start = self.__m_write_pos
            first = self.__m_capacity - w_start
            if block_len <= first:
                self.__m_buf[w_start : w_start + block_len] = src[:block_len]
            else:
                self.__m_buf[w_start:] = src[:first]
                self.__m_buf[: block_len - first] = src[first:block_len]
            self.__m_write_pos = (w_start + block_len) % self.__m_capacity
            return True
        except Exception as exc:
            raise RuntimeError("CircularDelayLine.__m_write failed") from exc
        finally:
            pass

    def m_write_and_read(self, src: np.ndarray, dst: np.ndarray, delay_samples: int) -> int:
        """Write src and copy it, delayed by delay_samples, into dst of the same length."""
        try:
            if src is None or dst is None:
                return 0
            block_len = int(src.shape[0])
            if block_len <= 0:
                return 0
            if not (self.__m_grow(block_len) and self.__m_write(src, block_len)):
                raise RuntimeError("delay storage cannot take the block")
            return self.m_read_latest(dst[:block_len], delay_samples)
        except Exception as exc:
            raise RuntimeError("CircularDelayLine.m_write_and_read failed") from exc
        finally:
            pass

    def m_read_latest(self, dst: np.ndarray, delay_samples: int) -> int:
        """Fill dst with the sound of the last written block, delayed by delay_samples.

        dst must be as long as that block; a second delay of it can be read for a blend.
        """
        try:
            block_len = int(dst.shape[0])
            delay = max(0, min(self.__m_max_delay, delay_samples))
            r_start = (self.__m_write_pos - block_len - delay) % self.__m_capacity
            r_first = self.__m_capacity - r_start
            if block_len <= r_first:
                np.copyto(dst, self.__m_buf[r_start : r_start + block_len], casting="unsafe")
            else:
                dst[:r_first] = self.__m_buf[r_start:]
                dst[r_first:] = self.__m_buf[: block_len - r_first]
            return block_len
        except Exception as exc:
            raise RuntimeError("CircularDelayLine.m_read_latest failed") from exc
        finally:
            pass
