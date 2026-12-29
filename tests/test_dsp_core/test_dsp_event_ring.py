"""Unit tests for DspEventRing (lock-free real-time event transport)."""

import sys
import threading

from src.dsp_core import DspEventCode, DspEventRing, DspLog
from tests.support.allocation_meter import AllocationMeter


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
        """3 000 s_RtEvent calls never hold more than a few numbers, not even for a moment."""
        try:
            ring = DspLog.s_GetEventRing()
            ring.m_drain(100_000)
            slot = DspLog.s_RegisterComponent("alloc_probe")
            dropped = ring.m_get_dropped()

            def push() -> bool:
                """Report one event as a node does."""
                return DspLog.s_RtEvent(DspEventCode.SCRATCH_REALLOCATED, slot, 1.0, 2.0)

            assert push()
            assert AllocationMeter.s_PeakBytes(push, repeats=1000) < 1024
            assert ring.m_get_dropped() == dropped
        except Exception:
            raise
        finally:
            DspLog.s_GetEventRing().m_drain(100_000)

    def test_a_payload_travels_with_its_event_and_is_let_go(self) -> None:
        """The reference comes out with its own event; draining and clearing release it."""
        try:
            ring = DspEventRing(4)
            payload = ValueError("kept")
            held_before = sys.getrefcount(payload)
            assert ring.m_push(1, 0, 0.0, 0.0, 1, payload)
            assert ring.m_push(2, 0, 0.0, 0.0, 2)
            drained = ring.m_drain(10)
            assert drained[0].m_payload is payload and drained[1].m_payload is None
            del drained
            assert sys.getrefcount(payload) == held_before
            assert ring.m_push(1, 0, 0.0, 0.0, 3, payload) and ring.m_clear()
            assert sys.getrefcount(payload) == held_before
        except Exception:
            raise
        finally:
            pass
