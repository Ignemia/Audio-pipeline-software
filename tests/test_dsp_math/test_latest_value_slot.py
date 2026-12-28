"""LatestValueSlot: single-producer / single-consumer latest (p, seq) mailbox."""

import sys
import threading
import time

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
            published = threading.Event()

            def writer() -> int:
                """Publish consistent pairs until stopped."""
                i = 0
                while not stop.is_set():
                    i += 1
                    slot.m_publish(i / 1000.0, i)
                    published.set()
                return i

            th = threading.Thread(target=writer, daemon=True)
            previous_interval = sys.getswitchinterval()
            seen: set[int] = set()
            try:
                # Switch threads far more often, so reader and writer really interleave.
                sys.setswitchinterval(1e-6)
                th.start()
                assert published.wait(10.0)
                # Only a guard against hanging: 100 values normally take milliseconds.
                give_up = time.monotonic() + 60.0
                while len(seen) < 100 and time.monotonic() < give_up:
                    p, seq = slot.m_read()
                    assert abs(p - seq / 1000.0) < 1e-9
                    seen.add(seq)
            finally:
                stop.set()
                sys.setswitchinterval(previous_interval)
                th.join(timeout=2.0)
            assert len(seen) >= 100
        except Exception:
            raise
        finally:
            pass
