"""Mono FIFO that turns arbitrary block sizes into fixed-size analysis hops."""

import numpy as np

from src.dsp_core import PowerOfTwo
from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants


class MonoHopFramer:
    """Zero-allocation power-of-two FIFO yielding contiguous hop-sized frames in order."""

    def __init__(self, hop_size: int, capacity: int = 0) -> None:
        """Pre-allocate storage for at least four hops (or capacity samples)."""
        try:
            self.__m_hop_size: int = 1
            self.__m_capacity: int = 1
            self.__m_mask: int = 0
            self.__m_buf: np.ndarray = np.zeros(1, dtype=np.float32)
            self.__m_write_pos: int = 0
            self.__m_read_pos: int = 0
            if not self.m_configure(hop_size, capacity):
                raise ValueError(f"Invalid hop size {hop_size}")
        except Exception as exc:
            raise RuntimeError("Failed to initialize MonoHopFramer") from exc
        finally:
            pass

    def m_configure(self, hop_size: int, capacity: int = 0) -> bool:
        """(Re)allocate storage for hop_size and reset the FIFO (not real-time safe)."""
        try:
            if hop_size < DspPrimitiveConstants.MIN_HOP_SIZE:
                return False
            min_cap = max(hop_size * 4, capacity, DspPrimitiveConstants.MIN_FRAMER_CAPACITY)
            cap = PowerOfTwo.s_AtLeast(min_cap)
            self.__m_hop_size = hop_size
            self.__m_capacity = cap
            self.__m_mask = cap - 1
            self.__m_buf = np.zeros(cap, dtype=np.float32)
            return self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_get_hop_size(self) -> int:
        """Return the hop length in samples."""
        try:
            return self.__m_hop_size
        except Exception:
            return 0
        finally:
            pass

    def m_available(self) -> int:
        """Return queued (not yet popped) samples."""
        try:
            return self.__m_write_pos - self.__m_read_pos
        except Exception:
            return 0
        finally:
            pass

    def m_push(self, samples: np.ndarray, count: int) -> int:
        """Queue samples[:count]; samples beyond free space are dropped (newest)."""
        try:
            free = self.__m_capacity - (self.__m_write_pos - self.__m_read_pos)
            n = min(count, int(samples.shape[0]), free)
            if n <= 0:
                return 0
            idx = self.__m_write_pos & self.__m_mask
            first = min(n, self.__m_capacity - idx)
            np.copyto(self.__m_buf[idx : idx + first], samples[:first], casting="unsafe")
            if n > first:
                np.copyto(self.__m_buf[: n - first], samples[first:n], casting="unsafe")
            self.__m_write_pos += n
            return n
        except Exception:
            return 0
        finally:
            pass

    def m_has_hop(self) -> bool:
        """Return True when at least one full hop is queued."""
        try:
            return self.__m_write_pos - self.__m_read_pos >= self.__m_hop_size
        except Exception:
            return False
        finally:
            pass

    def m_pop_hop(self, out: np.ndarray) -> bool:
        """Copy the oldest hop into out[:hop] and consume it; False if none is queued."""
        try:
            hop = self.__m_hop_size
            if self.__m_write_pos - self.__m_read_pos < hop or out.shape[0] < hop:
                return False
            idx = self.__m_read_pos & self.__m_mask
            first = min(hop, self.__m_capacity - idx)
            np.copyto(out[:first], self.__m_buf[idx : idx + first], casting="unsafe")
            if hop > first:
                np.copyto(out[first:hop], self.__m_buf[: hop - first], casting="unsafe")
            self.__m_read_pos += hop
            return True
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Discard queued samples (including a partial hop)."""
        try:
            self.__m_buf.fill(DspConstants.ZERO)
            self.__m_write_pos = 0
            self.__m_read_pos = 0
            return True
        except Exception:
            return False
        finally:
            pass
