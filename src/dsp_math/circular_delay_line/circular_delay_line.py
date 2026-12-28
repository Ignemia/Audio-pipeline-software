"""Pre-allocated circular delay line."""

import numpy as np

from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants


class CircularDelayLine:
    """Pre-allocated circular ring delay buffer supporting bulk acoustic alignment."""

    def __init__(
        self,
        max_delay_samples: int = DspPrimitiveConstants.DEFAULT_MAX_DELAY_SAMPLES,
    ) -> None:
        """Initialize circular delay ring buffer."""
        try:
            self.__m_max_delay: int = 0
            self.__m_capacity: int = 0
            self.__m_buf: np.ndarray = np.zeros(1, dtype=np.float32)
            self.__m_write_pos: int = 0
            self.m_configure(max_delay_samples=max_delay_samples)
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

    def m_get_max_delay_samples(self) -> int:
        """Return maximum supported delay in samples."""
        try:
            return self.__m_max_delay
        except Exception:
            return 0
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

    def m_write_and_read(self, src: np.ndarray, dst: np.ndarray, delay_samples: int) -> int:
        """Write src[:n] and copy delayed signal (by delay_samples) into dst[:n]."""
        try:
            if src is None or dst is None:
                return 0
            n = int(src.shape[0])
            if n <= 0:
                return 0
            if self.__m_capacity < self.__m_max_delay + n:
                old_cap = self.__m_capacity
                new_cap = (
                    self.__m_max_delay + n + DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY
                )
                grown = np.zeros(new_cap, dtype=np.float32)
                tail = min(old_cap, new_cap)
                for idx in range(tail):
                    grown[idx] = self.__m_buf[(self.__m_write_pos - tail + idx) % old_cap]
                self.__m_buf = grown
                self.__m_capacity = new_cap
                self.__m_write_pos = tail % new_cap
            w_start = self.__m_write_pos
            first = self.__m_capacity - w_start
            if n <= first:
                self.__m_buf[w_start : w_start + n] = src[:n]
            else:
                self.__m_buf[w_start:] = src[:first]
                self.__m_buf[: n - first] = src[first:n]
            self.__m_write_pos = (w_start + n) % self.__m_capacity
            return self.m_read_latest(dst[:n], delay_samples)
        except Exception as exc:
            raise RuntimeError("CircularDelayLine.m_write_and_read failed") from exc
        finally:
            pass

    def m_read_latest(self, dst: np.ndarray, delay_samples: int) -> int:
        """Fill dst with the sound of the last written block, delayed by delay_samples.

        dst must be as long as that block; a second delay of it can be read for a blend.
        """
        try:
            n = int(dst.shape[0])
            d = max(0, min(self.__m_max_delay, delay_samples))
            r_start = (self.__m_write_pos - n - d) % self.__m_capacity
            r_first = self.__m_capacity - r_start
            if n <= r_first:
                np.copyto(dst, self.__m_buf[r_start : r_start + n], casting="unsafe")
            else:
                dst[:r_first] = self.__m_buf[r_start:]
                dst[r_first:] = self.__m_buf[: n - r_first]
            return n
        except Exception as exc:
            raise RuntimeError("CircularDelayLine.m_read_latest failed") from exc
        finally:
            pass
