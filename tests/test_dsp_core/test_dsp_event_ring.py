"""Unit tests for DspEventRing and DspObjectRing (lock-free real-time event transport)."""

import threading
import tracemalloc

from src.dsp_core import DspEventCode, DspEventRing, DspLog, DspObjectRing


class TestDspEventRing:
    """T-4003-28 / 29: order, exact drop counting and zero allocation on the producer path."""

    def test_spsc_order_and_drop_count(self) -> None:
        """A concurrent producer/consumer keeps order and accounts for every event."""
        try:
            ring = DspEventRing(1024)
            total = 100_000
            delivered: list[float] = []
            done = threading.Event()
            pushed_ok = [0]

            def consumer() -> None:
                """Drain event records until the producer signals completion."""
                while True:
                    finished = done.is_set()
                    batch = ring.m_drain(256)
                    delivered.extend(rec[2] for rec in batch)
                    if finished and not batch:
                        return

            worker = threading.Thread(target=consumer)
            worker.start()
            for i in range(total):
                if ring.m_push(1, 0, float(i), 0.0, i):
                    pushed_ok[0] += 1
            done.set()
            worker.join(10.0)
            assert delivered == sorted(delivered)
            assert len(delivered) == pushed_ok[0]
            assert pushed_ok[0] + ring.m_get_dropped() == total
        except Exception:
            raise
        finally:
            pass

    def test_overflow_drops_exactly_the_excess(self) -> None:
        """Without a consumer, capacity+10 pushes keep capacity events and drop exactly 10."""
        try:
            ring = DspEventRing(64)
            results = [ring.m_push(1, 0, float(i), 0.0, i) for i in range(74)]
            assert results.count(False) == 10
            assert ring.m_get_dropped() == 10
            drained = ring.m_drain(1000)
            assert [r[2] for r in drained] == [float(i) for i in range(64)]
            assert ring.m_drain(1) == []
        except Exception:
            raise
        finally:
            pass

    def test_push_creates_no_arrays(self) -> None:
        """tracemalloc over 3 000 s_RtEvent calls after warm-up: no growth on the producer path."""
        try:
            ring = DspLog.s_GetEventRing()
            ring.m_drain(100_000)
            slot = DspLog.s_RegisterComponent("alloc_probe")
            for _ in range(200):
                DspLog.s_RtEvent(DspEventCode.SCRATCH_REALLOCATED, slot, 1.0, 2.0)
            ring.m_drain(100_000)
            tracemalloc.start()
            before = tracemalloc.take_snapshot()
            for i in range(3000):
                DspLog.s_RtEvent(DspEventCode.SCRATCH_REALLOCATED, slot, float(i), 2.0)
            after = tracemalloc.take_snapshot()
            tracemalloc.stop()
            grown = sum(
                s.size_diff
                for s in after.compare_to(before, "filename")
                if "dsp_event_ring" in str(s.traceback) or "dsp_log" in str(s.traceback)
            )
            assert grown < 2048
        except Exception:
            raise
        finally:
            DspLog.s_GetEventRing().m_drain(100_000)

    def test_object_ring_put_take_and_full_slot(self) -> None:
        """Objects round-trip by index; a still-occupied slot refuses the new object."""
        try:
            ring = DspObjectRing(4)
            marker = ValueError("kept")
            idx = ring.m_put(marker)
            assert idx >= 0 and ring.m_take(idx) is marker
            assert ring.m_take(idx) is None
            first = [ring.m_put(i) for i in range(4)]
            assert first == [1, 2, 3, 0]
            assert ring.m_put("overflow") == -1
            assert ring.m_get_dropped() == 1
        except Exception:
            raise
        finally:
            pass
