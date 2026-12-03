"""Lock-free pre-allocated Single-Producer Single-Consumer (SPSC) float32 ring buffer."""

import numpy as np


class RingBufferConstants:
    """Power-of-two capacity limits and sentinel values for SPSC ring buffers."""

    DEFAULT_CAPACITY: int = 4096
    MIN_CAPACITY: int = 256
    MAX_CAPACITY: int = 65536
    ZERO_FLOAT: float = 0.0


class RingBufferKeys:
    """Canonical dictionary keys for ring buffer metrics serialization."""

    CAPACITY: str = "capacity"
    UNREAD_SAMPLES: str = "unread_samples"
    FILL_RATIO: str = "fill_ratio"
    OVERRUN_COUNT: str = "overrun_count"
    UNDERRUN_COUNT: str = "underrun_count"


class RingBufferMetrics:
    """Immutable telemetry snapshot for a single SpscRingBuffer."""

    def __init__(
        self,
        capacity: int,
        unread_samples: int,
        overrun_count: int,
        underrun_count: int,
    ) -> None:
        self._capacity: int = capacity
        self._unread_samples: int = unread_samples
        self._overrun_count: int = overrun_count
        self._underrun_count: int = underrun_count
        self._fill_ratio: float = (
            float(unread_samples) / float(capacity)
            if capacity > 0
            else RingBufferConstants.ZERO_FLOAT
        )

    def get_capacity(self) -> int:
        """Return total sample capacity."""
        return self._capacity

    def get_unread_samples(self) -> int:
        """Return currently queued unread samples."""
        return self._unread_samples

    def get_fill_ratio(self) -> float:
        """Return normalized fill ratio in [0.0, 1.0]."""
        return self._fill_ratio

    def get_overrun_count(self) -> int:
        """Return cumulative producer overrun events."""
        return self._overrun_count

    def get_underrun_count(self) -> int:
        """Return cumulative consumer underrun events."""
        return self._underrun_count

    def to_dict(self) -> dict[str, object]:
        """Serialize ring buffer diagnostics to a JSON-safe dictionary."""
        return {
            RingBufferKeys.CAPACITY: self._capacity,
            RingBufferKeys.UNREAD_SAMPLES: self._unread_samples,
            RingBufferKeys.FILL_RATIO: round(self._fill_ratio, 4),
            RingBufferKeys.OVERRUN_COUNT: self._overrun_count,
            RingBufferKeys.UNDERRUN_COUNT: self._underrun_count,
        }


class SpscRingBuffer:
    """Zero-allocation power-of-two float32 circular ring buffer (Rust rtrb parity)."""

    def __init__(self, capacity: int = RingBufferConstants.DEFAULT_CAPACITY) -> None:
        self._capacity: int = self._next_power_of_two(capacity)
        self._mask: int = self._capacity - 1
        self._buffer: np.ndarray = np.zeros(self._capacity, dtype=np.float32)
        self._write_pos: int = 0
        self._read_pos: int = 0
        self._overrun_count: int = 0
        self._underrun_count: int = 0

    @classmethod
    def _next_power_of_two(cls, requested: int) -> int:
        """Clamp requested capacity and round up to the nearest power of two."""
        clamped = max(
            RingBufferConstants.MIN_CAPACITY,
            min(RingBufferConstants.MAX_CAPACITY, requested),
        )
        return 1 << (clamped - 1).bit_length()

    def get_capacity(self) -> int:
        """Return power-of-two buffer capacity in samples."""
        return self._capacity

    def available_read(self) -> int:
        """Return number of unread samples currently available to the consumer."""
        return max(0, self._write_pos - self._read_pos)

    def available_write(self) -> int:
        """Return number of free sample slots available to the producer."""
        return max(0, self._capacity - (self._write_pos - self._read_pos))

    def write(self, samples: np.ndarray) -> int:
        """Write contiguous float32 samples without blocking or allocating; returns written count.
        """
        n = int(samples.shape[0])
        if n == 0:
            return 0

        free = self._capacity - (self._write_pos - self._read_pos)
        if free <= 0:
            self._overrun_count += 1
            return 0

        to_write = n if n <= free else free
        if to_write < n:
            self._overrun_count += 1

        w_idx = self._write_pos & self._mask
        first_chunk = self._capacity - w_idx
        if to_write < first_chunk:
            first_chunk = to_write
        second_chunk = to_write - first_chunk

        self._buffer[w_idx : w_idx + first_chunk] = samples[:first_chunk]
        if second_chunk > 0:
            self._buffer[:second_chunk] = samples[first_chunk:to_write]

        self._write_pos += to_write
        return to_write

    def read_into(self, out_buffer: np.ndarray) -> int:
        """Copy available samples into pre-allocated out_buffer; zero-fills tail on underrun."""
        requested = int(out_buffer.shape[0])
        if requested == 0:
            return 0

        avail = self._write_pos - self._read_pos
        to_read = requested if requested <= avail else avail

        if to_read > 0:
            r_idx = self._read_pos & self._mask
            first_chunk = self._capacity - r_idx
            if to_read < first_chunk:
                first_chunk = to_read
            second_chunk = to_read - first_chunk

            out_buffer[:first_chunk] = self._buffer[r_idx : r_idx + first_chunk]
            if second_chunk > 0:
                out_buffer[first_chunk:to_read] = self._buffer[:second_chunk]

            self._read_pos += to_read

        if to_read < requested:
            out_buffer[to_read:requested] = RingBufferConstants.ZERO_FLOAT
            self._underrun_count += 1

        return to_read

    def skip(self, count: int) -> int:
        """Advance read cursor by up to available unread samples without allocation."""
        avail = max(0, self._write_pos - self._read_pos)
        to_skip = max(0, min(count, avail))
        self._read_pos += to_skip
        return to_skip

    def get_overrun_count(self) -> int:
        """Return cumulative producer overrun count."""
        return self._overrun_count

    def get_underrun_count(self) -> int:
        """Return cumulative consumer underrun count."""
        return self._underrun_count

    def get_metrics(self) -> RingBufferMetrics:
        """Return immutable diagnostic snapshot."""
        return RingBufferMetrics(
            capacity=self._capacity,
            unread_samples=self.available_read(),
            overrun_count=self._overrun_count,
            underrun_count=self._underrun_count,
        )

    def reset(self) -> bool:
        """Reset cursors, counters, and zero out internal sample storage."""
        self._buffer.fill(RingBufferConstants.ZERO_FLOAT)
        self._write_pos = 0
        self._read_pos = 0
        self._overrun_count = 0
        self._underrun_count = 0
        return True


__all__ = [
    "RingBufferConstants",
    "RingBufferKeys",
    "RingBufferMetrics",
    "SpscRingBuffer",
]
