"""Zero-allocation power-of-two float32 circular ring buffer."""

import numpy as np

from src.dsp_core import PowerOfTwo
from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.ring_buffer_constants import RingBufferConstants
from src.dsp_math.ring_buffer_metrics import RingBufferMetrics
from src.dsp_math.ring_copy import RingCopy


class SpscRingBuffer:
    """Zero-allocation power-of-two float32 circular ring buffer."""

    def __init__(self, capacity: int = RingBufferConstants.DEFAULT_CAPACITY) -> None:
        """Pre-allocate power-of-two circular storage buffer."""
        try:
            self.__m_capacity: int = SpscRingBuffer.c_NextPowerOfTwo(capacity)
            self.__m_mask: int = self.__m_capacity - 1
            self.__m_buffer: np.ndarray = np.zeros(self.__m_capacity, dtype=np.float32)
            self.__m_write_pos: int = 0
            self.__m_read_pos: int = 0
            self.__m_overrun_count: int = 0
            self.__m_underrun_count: int = 0
        except Exception as exc:
            raise RuntimeError(f"Failed initializing SpscRingBuffer: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Ensure(ring: "SpscRingBuffer | None", frames: int) -> "SpscRingBuffer":
        """Return ring when its size already fits frames, else a new empty ring that does."""
        try:
            wanted = SpscRingBuffer.c_NextPowerOfTwo(frames)
            if ring is not None and ring.m_get_capacity() == wanted:
                return ring
            return SpscRingBuffer(wanted)
        except Exception as exc:
            raise RuntimeError(f"Failed sizing SpscRingBuffer: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_NextPowerOfTwo(requested: int) -> int:
        """Clamp requested capacity and round up to nearest power of two."""
        try:
            clamped = max(
                RingBufferConstants.MIN_CAPACITY,
                min(RingBufferConstants.MAX_CAPACITY, requested),
            )
            return PowerOfTwo.s_AtLeast(clamped)
        except Exception:
            return RingBufferConstants.DEFAULT_CAPACITY
        finally:
            pass

    def m_get_capacity(self) -> int:
        """Return power-of-two buffer capacity in samples."""
        try:
            return self.__m_capacity
        except Exception:
            return 0
        finally:
            pass

    def m_available_read(self) -> int:
        """Return number of unread samples currently available to consumer."""
        try:
            return max(0, self.__m_write_pos - self.__m_read_pos)
        except Exception:
            return 0
        finally:
            pass

    def m_available_write(self) -> int:
        """Return number of free sample slots available to producer."""
        try:
            return max(0, self.__m_capacity - (self.__m_write_pos - self.__m_read_pos))
        except Exception:
            return 0
        finally:
            pass

    def m_write(self, samples: np.ndarray) -> int:
        """Write contiguous float32 samples without blocking or allocating.

        Returns how many were taken. Lost samples, also those of a failed write, count as an
        overrun.
        """
        try:
            frame_count = int(samples.shape[0])
            if frame_count == 0:
                return 0
            free = self.__m_capacity - (self.__m_write_pos - self.__m_read_pos)
            if free <= 0:
                self.__m_overrun_count += 1
                return 0
            to_write = frame_count if frame_count <= free else free
            if to_write < frame_count:
                self.__m_overrun_count += 1

            w_idx = self.__m_write_pos & self.__m_mask
            RingCopy.s_CopyIn(self.__m_buffer, w_idx, samples, to_write)
            self.__m_write_pos += to_write
            return to_write
        except Exception:
            self.__m_overrun_count += 1
            return 0
        finally:
            pass

    def m_read_into(self, out_buffer: np.ndarray) -> int:
        """Copy available samples into pre-allocated out_buffer; zero-fills on underrun.

        A failed read counts as an underrun too and gives silence, never the old samples.
        """
        try:
            requested = int(out_buffer.shape[0])
            if requested == 0:
                return 0
            avail = self.__m_write_pos - self.__m_read_pos
            to_read = requested if requested <= avail else avail

            if to_read > 0:
                r_idx = self.__m_read_pos & self.__m_mask
                RingCopy.s_CopyOut(self.__m_buffer, r_idx, out_buffer, to_read)
                self.__m_read_pos += to_read

            if to_read < requested:
                out_buffer[to_read:requested] = DspConstants.ZERO
                self.__m_underrun_count += 1
            return to_read
        except Exception:
            return self.__m_fail_read(out_buffer)
        finally:
            pass

    def __m_fail_read(self, out_buffer: np.ndarray) -> int:
        """Count a failed read and silence out_buffer; it returns 0 samples."""
        try:
            self.__m_underrun_count += 1
            out_buffer.fill(DspConstants.ZERO)
            return 0
        except Exception:
            return 0  # the audio callback goes on; there is no buffer to silence
        finally:
            pass

    def m_skip(self, count: int) -> int:
        """Advance read cursor by up to available unread samples without allocation."""
        try:
            avail = max(0, self.__m_write_pos - self.__m_read_pos)
            to_skip = max(0, min(count, avail))
            self.__m_read_pos += to_skip
            return to_skip
        except Exception:
            return 0
        finally:
            pass

    def m_get_write_position(self) -> int:
        """Return the producer's monotonic write cursor (read-only snapshot for any thread)."""
        try:
            return self.__m_write_pos
        except Exception:
            return 0
        finally:
            pass

    def m_skip_to(self, position: int) -> int:
        """Consumer only: advance the read cursor up to position (clamped to written data)."""
        try:
            target = min(position, self.__m_write_pos)
            to_skip = max(0, target - self.__m_read_pos)
            self.__m_read_pos += to_skip
            return to_skip
        except Exception:
            return 0
        finally:
            pass

    def m_get_overrun_count(self) -> int:
        """Return cumulative producer overrun count."""
        try:
            return self.__m_overrun_count
        except Exception:
            return 0
        finally:
            pass

    def m_get_underrun_count(self) -> int:
        """Return cumulative consumer underrun count."""
        try:
            return self.__m_underrun_count
        except Exception:
            return 0
        finally:
            pass

    def m_get_metrics(self) -> RingBufferMetrics:
        """Return immutable diagnostic snapshot."""
        try:
            return RingBufferMetrics(
                capacity=self.__m_capacity,
                unread_samples=self.m_available_read(),
                overrun_count=self.__m_overrun_count,
                underrun_count=self.__m_underrun_count,
            )
        except Exception:
            return RingBufferMetrics(0, 0, 0, 0)
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset cursors, counters, and zero out internal sample storage."""
        try:
            self.__m_buffer.fill(DspConstants.ZERO)
            self.__m_write_pos = 0
            self.__m_read_pos = 0
            self.__m_overrun_count = 0
            self.__m_underrun_count = 0
            return True
        except Exception:
            return False
        finally:
            pass
