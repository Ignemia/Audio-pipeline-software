"""Single-thread sample queue on a power-of-two ring."""

import numpy as np

from src.dsp_core import PowerOfTwo
from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.ring_copy import RingCopy


class SampleFifo:
    """Queue without allocation after construction; SpscRingBuffer is the one for two threads."""

    def __init__(self, min_capacity: int) -> None:
        """Allocate room for at least min_capacity samples."""
        try:
            self.__m_capacity: int = PowerOfTwo.s_AtLeast(min_capacity)
            self.__m_mask: int = self.__m_capacity - 1
            self.__m_buf: np.ndarray = np.zeros(self.__m_capacity, dtype=np.float32)
            self.__m_write_pos: int = 0
            self.__m_read_pos: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize SampleFifo") from exc
        finally:
            pass

    def m_queued(self) -> int:
        """Return how many samples wait to be read."""
        try:
            return self.__m_write_pos - self.__m_read_pos
        except Exception as exc:
            raise RuntimeError("SampleFifo.m_queued failed") from exc
        finally:
            pass

    def m_write(self, samples: np.ndarray, count: int) -> int:
        """Queue samples[:count]; return how many fitted. 0 only means full or nothing given."""
        try:
            free = self.__m_capacity - self.m_queued()
            fitting = min(count, int(samples.shape[0]), free)
            if fitting <= 0:
                return 0
            RingCopy.s_CopyIn(self.__m_buf, self.__m_write_pos & self.__m_mask, samples, fitting)
            self.__m_write_pos += fitting
            return fitting
        except Exception as exc:
            raise RuntimeError("SampleFifo.m_write failed") from exc
        finally:
            pass

    def m_read(self, out: np.ndarray, count: int) -> int:
        """Move up to count samples into out; return how many there were. 0 only means empty.

        Raises when out is too short; the samples then stay queued.
        """
        try:
            ready = min(count, self.m_queued())
            if ready <= 0:
                return 0
            if out.shape[0] < ready:
                raise ValueError(f"output holds {out.shape[0]} of {ready} samples")
            RingCopy.s_CopyOut(self.__m_buf, self.__m_read_pos & self.__m_mask, out, ready)
            self.__m_read_pos += ready
            return ready
        except Exception as exc:
            raise RuntimeError("SampleFifo.m_read failed") from exc
        finally:
            pass

    def m_clear(self, silence: int = 0) -> bool:
        """Drop everything, then queue silence zero samples."""
        try:
            self.__m_buf.fill(DspConstants.ZERO)
            self.__m_read_pos = 0
            self.__m_write_pos = silence
            return True
        except Exception:
            return False
        finally:
            pass
