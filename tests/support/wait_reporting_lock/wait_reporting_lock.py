"""Re-entrant lock stand-in that tells when a thread has to wait for it."""

import threading


class WaitReportingLock:
    """A real re-entrant lock; m_waiting is set once another thread blocks on it."""

    def __init__(self) -> None:
        """Start free, with nobody waiting."""
        try:
            self.__m_lock: threading.RLock = threading.RLock()
            self.m_waiting: threading.Event = threading.Event()
        except Exception:
            raise
        finally:
            pass

    def __enter__(self) -> "WaitReportingLock":
        """Take the lock, reporting a wait when another thread holds it."""
        try:
            if not self.__m_lock.acquire(blocking=False):
                self.m_waiting.set()
                self.__m_lock.acquire()
            return self
        except Exception:
            raise
        finally:
            pass

    def __exit__(self, *exc_info: object) -> bool:
        """Release; never swallow an exception."""
        try:
            _ = exc_info
            self.__m_lock.release()
            return False
        except Exception:
            return False
        finally:
            pass
