"""Hop-aligned dual-stream framing ring buffers."""

import numpy as np

from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants
from src.dsp_math.sample_fifo import SampleFifo


class AudioHopFramer:
    """Zero-allocation dual-input/single-output circular FIFO framing blocks to hops."""

    def __init__(
        self,
        hop_size: int = DspPrimitiveConstants.DEFAULT_STFT_HOP,
        capacity: int = DspPrimitiveConstants.DEFAULT_FRAMER_CAPACITY,
    ) -> None:
        """Initialize circular input/output FIFO buffers."""
        try:
            self.__m_hop_size: int = max(DspPrimitiveConstants.MIN_HOP_SIZE, hop_size)
            min_cap = max(
                DspPrimitiveConstants.MIN_FRAMER_CAPACITY,
                self.__m_hop_size * DspPrimitiveConstants.FRAMER_MIN_HOPS,
                capacity,
            )
            self.__m_in_a: SampleFifo = SampleFifo(min_cap)
            self.__m_in_b: SampleFifo = SampleFifo(min_cap)
            self.__m_out: SampleFifo = SampleFifo(min_cap)
            if not self.m_reset():
                raise ValueError("the buffers were not cleared")
        except Exception as exc:
            raise RuntimeError("Failed to initialize AudioHopFramer") from exc
        finally:
            pass

    def m_get_input_queued(self) -> int:
        """Return unread samples queued in the input FIFOs."""
        try:
            return self.__m_in_a.m_queued()
        except Exception as exc:
            raise RuntimeError("AudioHopFramer.m_get_input_queued failed") from exc
        finally:
            pass

    def m_get_output_queued(self) -> int:
        """Return unread samples queued in the output FIFO."""
        try:
            return self.__m_out.m_queued()
        except Exception as exc:
            raise RuntimeError("AudioHopFramer.m_get_output_queued failed") from exc
        finally:
            pass

    def m_is_clean_aligned(self) -> bool:
        """Return True when input FIFO is empty."""
        try:
            return self.m_get_input_queued() == 0
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear input/output FIFOs and prime output FIFO with hop_size zeros."""
        try:
            return (
                self.__m_in_a.m_clear()
                and self.__m_in_b.m_clear()
                and self.__m_out.m_clear(silence=self.__m_hop_size)
            )
        except Exception:
            return False
        finally:
            pass

    def m_push_pair(self, sig_a: np.ndarray, sig_b: np.ndarray, count: int) -> int:
        """Enqueue count paired samples into circular input FIFOs without allocation."""
        try:
            usable = min(count, int(sig_a.shape[0]), int(sig_b.shape[0]))
            written = self.__m_in_a.m_write(sig_a, usable)
            if self.__m_in_b.m_write(sig_b, written) != written:
                raise RuntimeError("the input queues are out of step")
            return written
        except Exception as exc:
            raise RuntimeError("AudioHopFramer.m_push_pair failed") from exc
        finally:
            pass

    def m_has_hop(self) -> bool:
        """Return True when at least one complete hop_size frame is ready to pop."""
        try:
            return self.m_get_input_queued() >= self.__m_hop_size
        except Exception as exc:
            raise RuntimeError("AudioHopFramer.m_has_hop failed") from exc
        finally:
            pass

    def m_pop_hop_pair(self, dst_a: np.ndarray, dst_b: np.ndarray) -> bool:
        """Pop hop_size samples of both inputs into dst_a, dst_b; False only without a full hop.

        Raises when a destination is too short, so a loop over the hops always ends.
        """
        try:
            if not self.m_has_hop():
                return False
            hop = self.__m_hop_size
            if min(dst_a.shape[0], dst_b.shape[0]) < hop:
                raise ValueError(f"destination shorter than the hop of {hop} samples")
            return self.__m_in_a.m_read(dst_a, hop) == self.__m_in_b.m_read(dst_b, hop) == hop
        except Exception as exc:
            raise RuntimeError("AudioHopFramer.m_pop_hop_pair failed") from exc
        finally:
            pass

    def m_push_output_hop(self, src_out: np.ndarray) -> int:
        """Push up to hop_size processed samples into the output FIFO (fewer when it is full)."""
        try:
            return self.__m_out.m_write(src_out, self.__m_hop_size)
        except Exception as exc:
            raise RuntimeError("AudioHopFramer.m_push_output_hop failed") from exc
        finally:
            pass

    def m_pop_output(self, dst_out: np.ndarray, count: int) -> int:
        """Pop count continuous output samples into dst_out[:count], zero-padding underruns."""
        try:
            wanted = min(count, int(dst_out.shape[0]))
            if wanted <= 0:
                return 0
            popped = self.__m_out.m_read(dst_out, wanted)
            if popped < wanted:
                dst_out[popped:wanted] = DspConstants.ZERO
            return popped
        except Exception as exc:
            raise RuntimeError("AudioHopFramer.m_pop_output failed") from exc
        finally:
            pass
