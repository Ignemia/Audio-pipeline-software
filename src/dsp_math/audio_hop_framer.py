"""Hop-aligned dual-stream framing ring buffers."""

import numpy as np

from src.dsp_math.constants import DspConstants
from src.dsp_math.primitive_constants import DspPrimitiveConstants


class AudioHopFramer:
    """Zero-allocation dual-input/single-output circular FIFO framing arbitrary blocks to exact
    hops.
    """

    def __init__(
        self,
        hop_size: int = DspPrimitiveConstants.DEFAULT_STFT_HOP,
        capacity: int = DspPrimitiveConstants.DEFAULT_FRAMER_CAPACITY,
    ) -> None:
        self._hop_size: int = max(DspPrimitiveConstants.MIN_HOP_SIZE, hop_size)
        min_cap = max(DspPrimitiveConstants.MIN_FRAMER_CAPACITY, self._hop_size * 4, capacity)
        cap = 1 << (min_cap - 1).bit_length()
        self._capacity: int = cap
        self._mask: int = cap - 1
        self._in_a: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._in_b: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._out_fifo: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._in_w: int = 0
        self._in_r: int = 0
        self._out_w: int = 0
        self._out_r: int = 0
        self.reset()

    def get_hop_size(self) -> int:
        """Return fixed processing hop size in samples."""
        return self._hop_size

    def get_input_queued(self) -> int:
        """Return unread samples queued in the input FIFOs."""
        return max(0, self._in_w - self._in_r)

    def get_output_queued(self) -> int:
        """Return unread samples queued in the output FIFO."""
        return max(0, self._out_w - self._out_r)

    def is_clean_aligned(self) -> bool:
        """Return True when input FIFO is empty and only initial hop priming remains."""
        return self.get_input_queued() == 0

    def reset(self) -> bool:
        """Clear input/output FIFOs and prime output FIFO with hop_size zero samples."""
        self._in_a.fill(DspConstants.ZERO)
        self._in_b.fill(DspConstants.ZERO)
        self._out_fifo.fill(DspConstants.ZERO)
        self._in_w = 0
        self._in_r = 0
        self._out_r = 0
        self._out_w = self._hop_size
        return True

    @classmethod
    def _ring_write(
        cls,
        buf: np.ndarray,
        mask: int,
        cap: int,
        write_pos: int,
        src: np.ndarray,
        count: int,
    ) -> int:
        idx = write_pos & mask
        first = cap - idx
        if count < first:
            first = count
        second = count - first
        np.copyto(buf[idx : idx + first], src[:first], casting="unsafe")
        if second > 0:
            np.copyto(buf[:second], src[first:count], casting="unsafe")
        return write_pos + count

    @classmethod
    def _ring_read(
        cls,
        buf: np.ndarray,
        mask: int,
        cap: int,
        read_pos: int,
        dst: np.ndarray,
        count: int,
    ) -> int:
        idx = read_pos & mask
        first = cap - idx
        if count < first:
            first = count
        second = count - first
        np.copyto(dst[:first], buf[idx : idx + first], casting="unsafe")
        if second > 0:
            np.copyto(dst[first:count], buf[:second], casting="unsafe")
        return read_pos + count

    def push_pair(self, sig_a: np.ndarray, sig_b: np.ndarray, count: int) -> int:
        """Enqueue count paired samples into internal circular input FIFOs without allocation."""
        n = min(count, int(sig_a.shape[0]), int(sig_b.shape[0]))
        if n <= 0:
            return 0
        free = self._capacity - self.get_input_queued()
        to_write = n if n <= free else free
        if to_write <= 0:
            return 0
        self._ring_write(self._in_a, self._mask, self._capacity, self._in_w, sig_a, to_write)
        self._in_w = self._ring_write(
            self._in_b, self._mask, self._capacity, self._in_w, sig_b, to_write
        )
        return to_write

    def has_hop(self) -> bool:
        """Return True when at least one complete hop_size frame is ready to pop."""
        return self.get_input_queued() >= self._hop_size

    def pop_hop_pair(self, dst_a: np.ndarray, dst_b: np.ndarray) -> bool:
        """Pop exact hop_size samples from both input FIFOs into dst_a[:hop], dst_b[:hop]."""
        if not self.has_hop():
            return False
        h = self._hop_size
        self._ring_read(self._in_a, self._mask, self._capacity, self._in_r, dst_a, h)
        self._in_r = self._ring_read(self._in_b, self._mask, self._capacity, self._in_r, dst_b, h)
        return True

    def push_output_hop(self, src_out: np.ndarray) -> int:
        """Push exact hop_size processed samples into the output FIFO."""
        h = min(self._hop_size, int(src_out.shape[0]))
        if h <= 0:
            return 0
        free = self._capacity - self.get_output_queued()
        to_write = h if h <= free else free
        if to_write <= 0:
            return 0
        self._out_w = self._ring_write(
            self._out_fifo, self._mask, self._capacity, self._out_w, src_out, to_write
        )
        return to_write

    def pop_output(self, dst_out: np.ndarray, count: int) -> int:
        """Pop count continuous output samples into dst_out[:count], zero-padding any underrun."""
        req = min(count, int(dst_out.shape[0]))
        if req <= 0:
            return 0
        avail = self.get_output_queued()
        to_read = req if req <= avail else avail
        if to_read > 0:
            self._out_r = self._ring_read(
                self._out_fifo, self._mask, self._capacity, self._out_r, dst_out, to_read
            )
        if to_read < req:
            dst_out[to_read:req] = DspConstants.ZERO
        return to_read
