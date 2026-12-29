"""Mono FIFO that turns arbitrary block sizes into fixed-size analysis hops."""

import numpy as np

from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants
from src.dsp_math.sample_fifo import SampleFifo


class MonoHopFramer:
    """Zero-allocation power-of-two FIFO yielding contiguous hop-sized frames in order."""

    def __init__(self, hop_size: int) -> None:
        """Pre-allocate storage for at least FRAMER_MIN_HOPS hops."""
        try:
            self.__m_hop_size: int = 1
            self.__m_fifo: SampleFifo = SampleFifo(1)
            if not self.m_configure(hop_size):
                raise ValueError(f"Invalid hop size {hop_size}")
        except Exception as exc:
            raise RuntimeError("Failed to initialize MonoHopFramer") from exc
        finally:
            pass

    def m_configure(self, hop_size: int) -> bool:
        """(Re)allocate storage for hop_size and reset the FIFO (not real-time safe)."""
        try:
            if hop_size < DspPrimitiveConstants.MIN_HOP_SIZE:
                return False
            min_cap = max(
                hop_size * DspPrimitiveConstants.FRAMER_MIN_HOPS,
                DspPrimitiveConstants.MIN_FRAMER_CAPACITY,
            )
            self.__m_fifo = SampleFifo(min_cap)
            self.__m_hop_size = hop_size
            return True
        except Exception:
            return False
        finally:
            pass

    def m_push(self, samples: np.ndarray, count: int) -> int:
        """Queue samples[:count]; samples beyond free space are dropped (newest).

        Returns how many were queued; raises when it cannot queue at all.
        """
        try:
            return self.__m_fifo.m_write(samples, count)
        except Exception as exc:
            raise RuntimeError("MonoHopFramer.m_push failed") from exc
        finally:
            pass

    def m_has_hop(self) -> bool:
        """Return True when at least one full hop is queued."""
        try:
            return self.__m_fifo.m_queued() >= self.__m_hop_size
        except Exception as exc:
            raise RuntimeError("MonoHopFramer.m_has_hop failed") from exc
        finally:
            pass

    def m_pop_hop(self, out: np.ndarray) -> bool:
        """Copy the oldest hop into out[:hop] and consume it; False only if none is queued.

        Raises when out is too short, so a loop over the hops always ends.
        """
        try:
            if not self.m_has_hop():
                return False
            return self.__m_fifo.m_read(out, self.__m_hop_size) == self.__m_hop_size
        except Exception as exc:
            raise RuntimeError("MonoHopFramer.m_pop_hop failed") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Discard queued samples (including a partial hop)."""
        try:
            return self.__m_fifo.m_clear()
        except Exception:
            return False
        finally:
            pass
