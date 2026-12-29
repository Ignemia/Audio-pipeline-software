"""Waits for the changes to settle before the settings are written."""

import threading
from collections.abc import Callable

from src.config.state_store_constants import StateStoreConstants


class DebouncedFlushTimer:
    """Has no lock of its own: the state store calls it while holding its lock.

    Every schedule and cancel starts a new generation, so a timer that already fired is told
    apart from the current one.
    """

    def __init__(self, debounce_sec: float, run_flush: Callable[[int], bool]) -> None:
        """run_flush gets the generation of the timer that fired."""
        try:
            self.__m_debounce_sec: float = max(
                StateStoreConstants.MIN_DEBOUNCE_SEC, float(debounce_sec)
            )
            self.__m_run_flush: Callable[[int], bool] = run_flush
            self.__m_timer: threading.Timer | None = None
            self.__m_generation: int = 0
            self.__m_closed: bool = False
        except Exception as exc:
            raise ValueError("Failed to initialize DebouncedFlushTimer") from exc
        finally:
            pass

    def m_open(self) -> bool:
        """Allow timers again after a close."""
        try:
            self.__m_closed = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_close(self) -> bool:
        """Cancel the pending timer and start no new one."""
        try:
            self.__m_closed = True
            return self.m_cancel()
        except Exception:
            return False
        finally:
            pass

    def m_cancel(self) -> bool:
        """Drop the pending timer and make its generation stale."""
        try:
            self.__m_generation += 1
            if self.__m_timer is not None:
                self.__m_timer.cancel()
                self.__m_timer = None
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_waiting(self) -> bool:
        """Return True from a schedule until the next cancel, also after the timer has fired."""
        try:
            return self.__m_timer is not None
        except Exception:
            return False
        finally:
            pass

    def m_schedule(self, wait_sec: float | None = None) -> bool:
        """(Re)start the wait, the usual one unless wait_sec is given; False once closed."""
        try:
            self.m_cancel()
            if self.__m_closed:
                return False
            timer = threading.Timer(
                self.__m_debounce_sec if wait_sec is None else wait_sec,
                self.__m_run_flush,
                args=(self.__m_generation,),
            )
            timer.daemon = True
            timer.name = StateStoreConstants.DEBOUNCE_TIMER_NAME
            self.__m_timer = timer
            timer.start()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_current(self, generation: int) -> bool:
        """Return True for the generation of the latest timer while open."""
        try:
            return not self.__m_closed and generation == self.__m_generation
        except Exception:
            return False
        finally:
            pass
