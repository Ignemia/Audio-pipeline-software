"""LatestValueSlot: single-producer / single-consumer latest (p, seq) mailbox."""

import threading

from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K


class TestLatestValueSlot:
    """Initial value, publish/read, reset, never-torn reads under contention."""

    def test_initial_publish_read_and_reset(self) -> None:
        """Slot starts at (0.0, 0); publish updates both; reset restores."""
        try:
            slot = M13PlanLoader.s_Require(K.MODULE_MATH, "LatestValueSlot")()
            assert slot.m_read() == (0.0, 0)
            slot.m_publish(0.75, 3)
            assert slot.m_read() == (0.75, 3)
            assert slot.m_reset() and slot.m_read() == (0.0, 0)
        except Exception:
            raise
        finally:
            pass

    def test_reads_are_never_torn_under_contention(self) -> None:
        """A reader running against a fast writer always sees p == seq / 1000."""
        try:
            slot = M13PlanLoader.s_Require(K.MODULE_MATH, "LatestValueSlot")()
            stop = threading.Event()

            def writer() -> int:
                """Publish consistent pairs until stopped."""
                i = 0
                while not stop.is_set():
                    i += 1
                    slot.m_publish(i / 1000.0, i)
                return i

            th = threading.Thread(target=writer, daemon=True)
            th.start()
            try:
                for _ in range(20000):
                    p, seq = slot.m_read()
                    assert abs(p - seq / 1000.0) < 1e-9
            finally:
                stop.set()
                th.join(timeout=2.0)
        except Exception:
            raise
        finally:
            pass
