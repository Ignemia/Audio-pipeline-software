"""The wait before the settings are written, with a timer the test fires by hand."""

import pytest

from src.config import StateStoreConstants
from src.config.debounced_flush_timer import DebouncedFlushTimer, debounced_flush_timer
from tests.support.manual_timer import ManualTimer

WAIT_S = 0.5


class TestDebouncedFlushTimer:
    """Only the latest timer of an open instance is current."""

    def setup_method(self) -> bool:
        """Remember the generations the timers hand over."""
        try:
            self.m_flushed: list[int] = []
            return True
        except Exception:
            raise
        finally:
            pass

    def m_flush(self, generation: int) -> bool:
        """Stand in for the store's flush."""
        try:
            self.m_flushed.append(generation)
            return True
        except Exception:
            raise
        finally:
            pass

    def test_a_new_schedule_replaces_the_pending_one(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The earlier timer is cancelled and its generation is stale."""
        try:
            timers = ManualTimer.s_Install(monkeypatch, debounced_flush_timer)
            timer = DebouncedFlushTimer(WAIT_S, self.m_flush)

            assert timer.m_schedule() and timer.m_schedule()

            first, second = timers
            assert first.m_cancelled and not second.m_cancelled
            assert second.m_started and second.daemon
            assert second.name == StateStoreConstants.DEBOUNCE_TIMER_NAME
            assert second.m_interval == WAIT_S
            first.m_fire()
            second.m_fire()
            old, new = self.m_flushed
            assert not timer.m_is_current(old)
            assert timer.m_is_current(new)
        except Exception:
            raise
        finally:
            pass

    def test_cancel_and_close_leave_nothing_current(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A closed instance starts no timer until it is opened again."""
        try:
            timers = ManualTimer.s_Install(monkeypatch, debounced_flush_timer)
            timer = DebouncedFlushTimer(WAIT_S, self.m_flush)

            assert timer.m_schedule()
            assert timer.m_cancel()
            timers[-1].m_fire()
            assert timers[-1].m_cancelled
            assert not timer.m_is_current(self.m_flushed[-1])

            assert timer.m_schedule()
            assert timer.m_close()
            timers[-1].m_fire()
            assert timers[-1].m_cancelled
            assert not timer.m_is_current(self.m_flushed[-1])
            assert timer.m_schedule() is False
            assert len(timers) == 2

            assert timer.m_open() and timer.m_schedule()
            timers[-1].m_fire()
            assert timer.m_is_current(self.m_flushed[-1])
        except Exception:
            raise
        finally:
            pass

    def test_a_wait_below_the_minimum_is_raised_to_it(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Zero does not mean writing at once on every change."""
        try:
            timers = ManualTimer.s_Install(monkeypatch, debounced_flush_timer)

            assert DebouncedFlushTimer(0.0, self.m_flush).m_schedule()

            assert timers[-1].m_interval == StateStoreConstants.MIN_DEBOUNCE_SEC
        except Exception:
            raise
        finally:
            pass
