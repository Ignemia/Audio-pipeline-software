"""The thread that writes the runtime log every few seconds."""

import threading
from collections.abc import Callable

from src.common import WorkerThread
from src.diagnostics.diagnostics_constants import DiagnosticsConstants
from src.dsp_core import ServiceResult


class RuntimeLogFlushWorker:
    """Waits for the interval or an early wake, then writes; one thread for the whole process.

    A stop makes it write once more before it ends.
    """

    THREAD_NAME: str = "RuntimeLogFlush"

    def __init__(self, run_flush: Callable[[], ServiceResult[int]]) -> None:
        """Nothing runs until m_start."""
        try:
            self.__m_run_flush: Callable[[], ServiceResult[int]] = run_flush
            self.__m_last_write: ServiceResult[int] | None = None
            self.__m_interval_s: float = DiagnosticsConstants.FLUSH_INTERVAL_S
            self.__m_wake: threading.Event = threading.Event()
            self.__m_worker: WorkerThread = WorkerThread(self.THREAD_NAME, self.__m_run)
        except Exception as exc:
            raise RuntimeError("Failed to initialize RuntimeLogFlushWorker") from exc
        finally:
            pass

    def __m_run(self) -> bool:
        """Thread body: rest, then write, until stopped; then the last write."""
        try:
            while self.__m_worker.m_begin_round():
                self.__m_wake.wait(self.__m_interval_s)
                self.__m_wake.clear()
                if not self.__m_worker.m_is_stop_requested():
                    self.__m_run_flush()
            self.__m_last_write = self.__m_run_flush()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start(self, interval_s: float) -> bool:
        """Start the thread (idempotent); a thread that did not stop in time works on."""
        try:
            self.__m_interval_s = interval_s
            self.__m_last_write = None
            return self.__m_worker.m_start().m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_wake(self) -> bool:
        """Write soon instead of at the end of the interval."""
        try:
            self.__m_wake.set()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_stop(self, timeout_s: float) -> bool:
        """Write once more and end the thread; False when it still wrote after timeout_s."""
        try:
            self.__m_worker.m_request_stop()
            self.__m_wake.set()
            return self.__m_worker.m_stop(timeout_s).m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_get_last_write(self) -> ServiceResult[int]:
        """Return the result of the write at the stop; an error while that is not done."""
        try:
            last_write = self.__m_last_write
            if last_write is None:
                return ServiceResult.s_Err(DiagnosticsConstants.MSG_LOG_BUSY)
            return last_write
        except Exception as exc:
            return ServiceResult.s_Err(f"Last write of the log unknown: {exc}")
        finally:
            pass
