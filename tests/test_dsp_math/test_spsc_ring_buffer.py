"""Unit and multithreaded stress tests for the lock-free SpscRingBuffer of dsp_math."""

import threading
import time

import numpy as np
import pytest

from src.audio import RingBufferKeys
from src.audio import SpscRingBuffer as AudioRing
from src.dsp_math import RingCopy, SpscRingBuffer


class TestSpscRingBuffer:
    """Verifies power-of-two sizing, wrap-around bit-exactness, underrun/overrun, and SPSC."""

    def test_same_class_from_both_packages(self) -> None:
        """src.dsp_math.SpscRingBuffer is the class re-exported by src.audio."""
        try:
            assert AudioRing is SpscRingBuffer
        except Exception:
            raise
        finally:
            pass

    def test_power_of_two_capacity_rounding(self) -> None:
        """Verify ring buffer rounds capacity up to power of two with minimum clamp."""
        try:
            ring = SpscRingBuffer(capacity=500)
            assert ring.m_get_capacity() == 512
            assert SpscRingBuffer(capacity=64).m_get_capacity() == 256
        except Exception:
            raise
        finally:
            pass

    def test_wrap_around_split_copy_is_bit_exact(self) -> None:
        """Verify split read/write across buffer wrap boundary is bit-exact."""
        try:
            ring = SpscRingBuffer(capacity=256)
            out = np.zeros(160, dtype=np.float32)

            first = np.arange(160, dtype=np.float32)
            assert ring.m_write(first) == 160
            assert ring.m_read_into(out) == 160
            np.testing.assert_array_equal(out, first)

            wrapped = np.arange(1000, 1200, dtype=np.float32)
            assert ring.m_write(wrapped) == 200
            out2 = np.zeros(200, dtype=np.float32)
            assert ring.m_read_into(out2) == 200
            np.testing.assert_array_equal(out2, wrapped)
            assert ring.m_get_overrun_count() == 0
            assert ring.m_get_underrun_count() == 0
        except Exception:
            raise
        finally:
            pass

    def test_overrun_and_underrun_zero_fill_behavior(self) -> None:
        """Verify overrun truncation, underrun zero padding, telemetry counts, and reset."""
        try:
            ring = SpscRingBuffer(capacity=256)
            big = np.ones(300, dtype=np.float32)
            written = ring.m_write(big)
            assert written == 256
            assert ring.m_get_overrun_count() == 1
            assert ring.m_available_write() == 0

            assert ring.m_write(np.ones(16, dtype=np.float32)) == 0
            assert ring.m_get_overrun_count() == 2

            drain = np.zeros(256, dtype=np.float32)
            assert ring.m_read_into(drain) == 256

            partial_in = np.full(20, 0.5, dtype=np.float32)
            ring.m_write(partial_in)
            out = np.full(64, 9.0, dtype=np.float32)
            read_n = ring.m_read_into(out)
            assert read_n == 20
            assert ring.m_get_underrun_count() == 1
            np.testing.assert_array_equal(out[:20], partial_in)
            np.testing.assert_array_equal(out[20:], np.zeros(44, dtype=np.float32))

            metrics = ring.m_get_metrics().m_to_dict()
            assert metrics[RingBufferKeys.OVERRUN_COUNT] == 2
            assert metrics[RingBufferKeys.UNDERRUN_COUNT] == 1
            assert ring.m_reset() is True
            assert ring.m_available_read() == 0
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_transfer_counts_and_never_repeats_old_sound(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Not the last block again but silence, and both failures show in the counters."""
        try:
            ring = SpscRingBuffer(capacity=256)
            ring.m_write(np.ones(100, dtype=np.float32))

            def fail_to_copy(*_: object) -> int:
                """Stand in for a copy that breaks."""
                raise ValueError("broken")

            monkeypatch.setattr(RingCopy, "s_CopyOut", fail_to_copy)
            monkeypatch.setattr(RingCopy, "s_CopyIn", fail_to_copy)
            out = np.full(64, 9.0, dtype=np.float32)
            assert ring.m_read_into(out) == 0
            assert not out.any() and ring.m_get_underrun_count() == 1
            assert ring.m_write(out) == 0 and ring.m_get_overrun_count() == 1
            assert ring.m_available_read() == 100
        except Exception:
            raise
        finally:
            pass

    def test_two_thread_spsc_stream_integrity_250k_samples(self) -> None:
        """Verify lock-free two-thread SPSC transfer of 256k floats without sample loss."""
        try:
            total_samples = 256_000
            block = 128
            ring = SpscRingBuffer(capacity=4096)
            received = np.zeros(total_samples, dtype=np.float32)
            producer_errors: list[str] = []

            def producer() -> bool:
                """Stream sequential blocks into SpscRingBuffer."""
                try:
                    cursor = 0
                    while cursor < total_samples:
                        if ring.m_available_write() >= block:
                            chunk = np.arange(cursor, cursor + block, dtype=np.float32)
                            w = ring.m_write(chunk)
                            if w != block:
                                producer_errors.append(f"short write {w}")
                            cursor += block
                        else:
                            time.sleep(0.0001)
                    return True
                except Exception:
                    raise
                finally:
                    pass

            t_prod = threading.Thread(target=producer, daemon=True)
            t_prod.start()

            scratch = np.zeros(block, dtype=np.float32)
            read_cursor = 0
            deadline = time.monotonic() + 10.0
            while read_cursor < total_samples and time.monotonic() < deadline:
                if ring.m_available_read() >= block:
                    r = ring.m_read_into(scratch)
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
        except Exception:
            raise
        finally:
            pass

    def test_skip_to_advances_read_cursor_only_up_to_written_data(self) -> None:
        """m_skip_to drops samples before a write-cursor mark and never passes the write cursor."""
        try:
            ring = SpscRingBuffer(capacity=64)
            ring.m_write(np.arange(10, dtype=np.float32))
            mark = ring.m_get_write_position()
            ring.m_write(np.arange(10, 14, dtype=np.float32))
            assert ring.m_skip_to(mark) == 10
            assert ring.m_available_read() == 4
            assert ring.m_skip_to(mark) == 0
            assert ring.m_skip_to(1000) == 4
            assert ring.m_available_read() == 0
            assert ring.m_get_write_position() == 14
        except Exception:
            raise
        finally:
            pass

    def test_drop_newest_overrun_counter_and_wraparound(self) -> None:
        """Writes beyond capacity are dropped (newest) and counted; data wraps correctly."""
        try:
            ring = SpscRingBuffer(1024)
            cap = ring.m_get_capacity()
            assert cap & (cap - 1) == 0
            data = np.arange(cap + 10, dtype=np.float32)
            assert ring.m_write(data) == cap and ring.m_get_overrun_count() >= 1
            out = np.zeros(cap, dtype=np.float32)
            assert ring.m_read_into(out) == cap
            np.testing.assert_array_equal(out, data[:cap])
            ring.m_write(data[:100])
            assert ring.m_read_into(out[:60]) == 60 and ring.m_available_read() == 40
        except Exception:
            raise
        finally:
            pass

    def test_ensure_keeps_a_ring_that_fits_and_replaces_one_that_does_not(self) -> None:
        """s_Ensure rounds up to a power of two before it compares sizes."""
        try:
            ring = SpscRingBuffer.s_Ensure(None, 3000)
            assert ring.m_get_capacity() == 4096
            assert SpscRingBuffer.s_Ensure(ring, 4096) is ring
            larger = SpscRingBuffer.s_Ensure(ring, 8192)
            assert larger is not ring and larger.m_get_capacity() == 8192
        except Exception:
            raise
        finally:
            pass
