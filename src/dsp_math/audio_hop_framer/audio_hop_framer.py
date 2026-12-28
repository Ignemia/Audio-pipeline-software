"""Hop-aligned dual-stream framing ring buffers."""

import numpy as np

from src.dsp_core import PowerOfTwo
from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants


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
                self.__m_hop_size * 4,
                capacity,
            )
            cap = PowerOfTwo.s_AtLeast(min_cap)
            self.__m_capacity: int = cap
            self.__m_mask: int = cap - 1
            self.__m_in_a: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.__m_in_b: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.__m_out_fifo: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.__m_in_w: int = 0
            self.__m_in_r: int = 0
            self.__m_out_w: int = 0
            self.__m_out_r: int = 0
            self.m_reset()
        except Exception as exc:
            raise RuntimeError("Failed to initialize AudioHopFramer") from exc
        finally:
            pass

    @staticmethod
    def c_RingWrite(
        buf: np.ndarray,
        mask: int,
        cap: int,
        write_pos: int,
        src: np.ndarray,
        count: int,
    ) -> int:
        """Write count samples into power-of-two ring buffer and return new cursor."""
        try:
            idx = write_pos & mask
            first = cap - idx
            if count < first:
                first = count
            second = count - first
            np.copyto(buf[idx : idx + first], src[:first], casting="unsafe")
            if second > 0:
                np.copyto(buf[:second], src[first:count], casting="unsafe")
            return write_pos + count
        except Exception as exc:
            raise RuntimeError("AudioHopFramer.c_RingWrite failed") from exc
        finally:
            pass

    @staticmethod
    def c_RingRead(
        buf: np.ndarray,
        mask: int,
        cap: int,
        read_pos: int,
        dst: np.ndarray,
        count: int,
    ) -> int:
        """Read count samples from power-of-two ring buffer and return new cursor."""
        try:
            idx = read_pos & mask
            first = cap - idx
            if count < first:
                first = count
            second = count - first
            np.copyto(dst[:first], buf[idx : idx + first], casting="unsafe")
            if second > 0:
                np.copyto(dst[first:count], buf[:second], casting="unsafe")
            return read_pos + count
        except Exception as exc:
            raise RuntimeError("AudioHopFramer.c_RingRead failed") from exc
        finally:
            pass

    def m_get_hop_size(self) -> int:
        """Return fixed processing hop size in samples."""
        try:
            return self.__m_hop_size
        except Exception:
            return DspPrimitiveConstants.DEFAULT_STFT_HOP
        finally:
            pass

    def m_get_input_queued(self) -> int:
        """Return unread samples queued in the input FIFOs."""
        try:
            return max(0, self.__m_in_w - self.__m_in_r)
        except Exception:
            return 0
        finally:
            pass

    def m_get_output_queued(self) -> int:
        """Return unread samples queued in the output FIFO."""
        try:
            return max(0, self.__m_out_w - self.__m_out_r)
        except Exception:
            return 0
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
            self.__m_in_a.fill(DspConstants.ZERO)
            self.__m_in_b.fill(DspConstants.ZERO)
            self.__m_out_fifo.fill(DspConstants.ZERO)
            self.__m_in_w = 0
            self.__m_in_r = 0
            self.__m_out_r = 0
            self.__m_out_w = self.__m_hop_size
            return True
        except Exception:
            return False
        finally:
            pass

    def m_push_pair(self, sig_a: np.ndarray, sig_b: np.ndarray, count: int) -> int:
        """Enqueue count paired samples into circular input FIFOs without allocation."""
        try:
            if sig_a is None or sig_b is None:
                return 0
            n = min(count, int(sig_a.shape[0]), int(sig_b.shape[0]))
            if n <= 0:
                return 0
            free = self.__m_capacity - self.m_get_input_queued()
            to_write = n if n <= free else free
            if to_write <= 0:
                return 0
            self.c_RingWrite(
                self.__m_in_a,
                self.__m_mask,
                self.__m_capacity,
                self.__m_in_w,
                sig_a,
                to_write,
            )
            self.__m_in_w = self.c_RingWrite(
                self.__m_in_b,
                self.__m_mask,
                self.__m_capacity,
                self.__m_in_w,
                sig_b,
                to_write,
            )
            return to_write
        except Exception as exc:
            raise RuntimeError("AudioHopFramer.m_push_pair failed") from exc
        finally:
            pass

    def m_has_hop(self) -> bool:
        """Return True when at least one complete hop_size frame is ready to pop."""
        try:
            return self.m_get_input_queued() >= self.__m_hop_size
        except Exception:
            return False
        finally:
            pass

    def m_pop_hop_pair(self, dst_a: np.ndarray, dst_b: np.ndarray) -> bool:
        """Pop exact hop_size samples from both input FIFOs into dst_a, dst_b."""
        try:
            if dst_a is None or dst_b is None or not self.m_has_hop():
                return False
            h = self.__m_hop_size
            self.c_RingRead(
                self.__m_in_a, self.__m_mask, self.__m_capacity, self.__m_in_r, dst_a, h
            )
            self.__m_in_r = self.c_RingRead(
                self.__m_in_b, self.__m_mask, self.__m_capacity, self.__m_in_r, dst_b, h
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def m_push_output_hop(self, src_out: np.ndarray) -> int:
        """Push up to hop_size processed samples into the output FIFO (fewer when it is full)."""
        try:
            if src_out is None:
                return 0
            h = min(self.__m_hop_size, int(src_out.shape[0]))
            if h <= 0:
                return 0
            free = self.__m_capacity - self.m_get_output_queued()
            to_write = h if h <= free else free
            if to_write <= 0:
                return 0
            self.__m_out_w = self.c_RingWrite(
                self.__m_out_fifo,
                self.__m_mask,
                self.__m_capacity,
                self.__m_out_w,
                src_out,
                to_write,
            )
            return to_write
        except Exception as exc:
            raise RuntimeError("AudioHopFramer.m_push_output_hop failed") from exc
        finally:
            pass

    def m_pop_output(self, dst_out: np.ndarray, count: int) -> int:
        """Pop count continuous output samples into dst_out[:count], zero-padding underruns."""
        try:
            if dst_out is None:
                return 0
            req = min(count, int(dst_out.shape[0]))
            if req <= 0:
                return 0
            avail = self.m_get_output_queued()
            to_read = req if req <= avail else avail
            if to_read > 0:
                self.__m_out_r = self.c_RingRead(
                    self.__m_out_fifo,
                    self.__m_mask,
                    self.__m_capacity,
                    self.__m_out_r,
                    dst_out,
                    to_read,
                )
            if to_read < req:
                dst_out[to_read:req] = DspConstants.ZERO
            return to_read
        except Exception as exc:
            raise RuntimeError("AudioHopFramer.m_pop_output failed") from exc
        finally:
            pass
