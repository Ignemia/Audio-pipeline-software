"""Says when a denoise model that keeps dying is given up."""

from collections import deque
from collections.abc import Callable

from src.dsp_core import DspLog
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants


class EngineRestartLimiter:
    """A limited number of restarts per minute; one more is a fault, which a good hop clears.

    So are as many failed starts in a row, because a start may take longer than the minute. After
    a minute's rest the next attempt is allowed.
    """

    def __init__(self, clock: Callable[[], float]) -> None:
        """clock returns seconds."""
        try:
            self.__m_clock: Callable[[], float] = clock
            self.__m_restarts: deque[float] = deque(maxlen=DenoiseConstants.MAX_RESTARTS)
            self.__m_failed_starts: int = 0  # in a row
            self.__m_last_failure: float = 0.0
            self.__m_fault: bool = False
        except Exception as exc:
            raise RuntimeError("Failed to initialize EngineRestartLimiter") from exc
        finally:
            pass

    def m_clear(self) -> bool:
        """A new engine: forget the restarts and the fault of the old one."""
        try:
            self.__m_restarts.clear()
            self.__m_failed_starts = 0
            self.__m_fault = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_begin_restart(self) -> bool:
        """Count one restart; False, and a fault, when there were too many."""
        try:
            now = self.__m_clock()
            window_s = DenoiseConstants.RESTART_WINDOW_S
            full = len(self.__m_restarts) == DenoiseConstants.MAX_RESTARTS
            too_often = full and now - self.__m_restarts[0] < window_s
            failing = self.__m_failed_starts >= DenoiseConstants.MAX_RESTARTS
            if too_often or (failing and now - self.__m_last_failure < window_s):
                if not self.__m_fault:  # a dead engine comes here on every hop
                    DspLog.s_Error(DenoiseConstants.MSG_CRASHED, DenoiseConstants.LOG_COMPONENT)
                self.__m_fault = True
                return False
            self.__m_restarts.append(now)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_end_restart(self, is_started: bool) -> bool:
        """Say how the start that was begun ended."""
        try:
            if not is_started:
                self.__m_failed_starts += 1
                self.__m_last_failure = self.__m_clock()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_note_good_hop(self) -> bool:
        """The engine works: no fault."""
        try:
            self.__m_failed_starts = 0
            self.__m_fault = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_report_failure(self, exc: Exception) -> bool:
        """The worker itself failed: a fault, logged once and not for every block."""
        try:
            if not self.__m_fault:
                DspLog.s_Error(
                    DenoiseConstants.MSG_WORKER_FAILED, DenoiseConstants.LOG_COMPONENT, exc=exc
                )
            self.__m_fault = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_fault(self) -> bool:
        """Return True while the engine is given up or the worker fails."""
        try:
            return self.__m_fault
        except Exception:
            return True
        finally:
            pass
