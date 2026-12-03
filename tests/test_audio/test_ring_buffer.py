"""Unit and multithreaded stress tests for lock-free SpscRingBuffer."""

import threading
import time

import numpy as np

from src.audio.ring_buffer import RingBufferKeys, SpscRingBuffer


class TestSpscRingBuffer:
    """Verifies power-of-two sizing, wrap-around bit-exactness, underrun/overrun, and SPSC
    concurrency.
    """

    def test_power_of_two_capacity_rounding(self) -> None:
        ring = SpscRingBuffer(capacity=500)
        assert ring.get_capacity() == 512
        assert SpscRingBuffer(capacity=64).get_capacity() == 256  # Min clamp

    def test_wrap_around_split_copy_is_bit_exact(self) -> None:
        ring = SpscRingBuffer(capacity=256)
        out = np.zeros(160, dtype=np.float32)

        # Advance cursor near end of ring so next write wraps around capacity boundary
        first = np.arange(160, dtype=np.float32)
        assert ring.write(first) == 160
        assert ring.read_into(out) == 160
        np.testing.assert_array_equal(out, first)

        # Now write 200 samples wrapping past index 256 -> [160..256) + [0..104)
        wrapped = np.arange(1000, 1200, dtype=np.float32)
        assert ring.write(wrapped) == 200
        out2 = np.zeros(200, dtype=np.float32)
        assert ring.read_into(out2) == 200
        np.testing.assert_array_equal(out2, wrapped)
        assert ring.get_overrun_count() == 0
        assert ring.get_underrun_count() == 0

    def test_overrun_and_underrun_zero_fill_behavior(self) -> None:
        ring = SpscRingBuffer(capacity=256)
        big = np.ones(300, dtype=np.float32)
        written = ring.write(big)
        assert written == 256
        assert ring.get_overrun_count() == 1
        assert ring.available_write() == 0

        # Writing while completely full increments overrun and writes 0
        assert ring.write(np.ones(16, dtype=np.float32)) == 0
        assert ring.get_overrun_count() == 2

        # Drain 256 then request 64 more -> underrun zero-filled
        drain = np.zeros(256, dtype=np.float32)
        assert ring.read_into(drain) == 256

        partial_in = np.full(20, 0.5, dtype=np.float32)
        ring.write(partial_in)
        out = np.full(64, 9.0, dtype=np.float32)
        read_n = ring.read_into(out)
        assert read_n == 20
        assert ring.get_underrun_count() == 1
        np.testing.assert_array_equal(out[:20], partial_in)
        np.testing.assert_array_equal(out[20:], np.zeros(44, dtype=np.float32))

        metrics = ring.get_metrics().to_dict()
        assert metrics[RingBufferKeys.OVERRUN_COUNT] == 2
        assert metrics[RingBufferKeys.UNDERRUN_COUNT] == 1
        assert ring.reset() is True
        assert ring.available_read() == 0

    def test_two_thread_spsc_stream_integrity_250k_samples(self) -> None:
        total_samples = 256_000
        block = 128
        ring = SpscRingBuffer(capacity=4096)
        received = np.zeros(total_samples, dtype=np.float32)
        producer_errors: list[str] = []

        def producer() -> None:
            cursor = 0
            while cursor < total_samples:
                if ring.available_write() >= block:
                    chunk = np.arange(cursor, cursor + block, dtype=np.float32)
                    w = ring.write(chunk)
                    if w != block:
                        producer_errors.append(f"short write {w}")
                    cursor += block
                else:
                    time.sleep(0.0001)

        t_prod = threading.Thread(target=producer, daemon=True)
        t_prod.start()

        scratch = np.zeros(block, dtype=np.float32)
        read_cursor = 0
        deadline = time.monotonic() + 10.0
        while read_cursor < total_samples and time.monotonic() < deadline:
            if ring.available_read() >= block:
                r = ring.read_into(scratch)
                assert r == block
                received[read_cursor : read_cursor + block] = scratch
                read_cursor += block
            else:
                time.sleep(0.0001)

        t_prod.join(timeout=2.0)
        assert not producer_errors
        assert read_cursor == total_samples
        expected = np.arange(total_samples, dtype=np.float32)
        np.testing.assert_array_equal(received, expected)
