"""A WorkerThread with a fixed rhythm: wait the interval, do one step, until stopped."""

from collections.abc import Callable

from src.common.worker_thread import WorkerThread
from src.dsp_core import DspLog, ServiceResult, StatusCode


class PeriodicWorker:
    """Runs one step per interval on its own thread; a failed step does not end the rhythm."""

    MSG_STEP_FAILED: str = "A periodic step failed; not logged again until a step works"

    def __init__(
        self,
        name: str,
        interval_s: float,
        run_step: Callable[[], object],
        is_daemon: bool = True,
    ) -> None:
        """Nothing runs until m_start; the first step comes one interval after the start."""
        try:
            self.__m_interval_s: float = interval_s
            self.__m_run_step: Callable[[], object] = run_step
            self.__m_name: str = name
            self.__m_is_failing: bool = False  # the error of this run of failures is logged
            self.__m_worker: WorkerThread = WorkerThread(name, self.__m_run, is_daemon)
        except Exception as exc:
            raise RuntimeError("Failed to initialize PeriodicWorker") from exc
        finally:
            pass

    def __m_step_once(self) -> bool:
        """Run the step; after an error the next round runs as planned."""
        try:
            self.__m_run_step()
            self.__m_is_failing = False
            return True
        except Exception as exc:
            if not self.__m_is_failing:
                self.__m_is_failing = True
                DspLog.s_Error(self.MSG_STEP_FAILED, self.__m_name, exc=exc)
            return False
        finally:
            pass

    def __m_run(self) -> bool:
        """Thread body: one step per interval until stopped."""
        try:
            while not self.__m_worker.m_wait_for_stop(self.__m_interval_s):
                self.__m_step_once()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Start the thread (idempotent)."""
        try:
            return self.__m_worker.m_start()
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_is_running(self) -> bool:
        """Return True while the thread lives."""
        try:
            return self.__m_worker.m_is_running()
        except Exception:
            return False
        finally:
            pass

    def m_request_stop(self) -> bool:
        """End after the present step without waiting; the step may call this itself."""
        try:
            return self.__m_worker.m_request_stop()
        except Exception:
            return False
        finally:
            pass

    def m_stop(self, timeout_s: float) -> ServiceResult[bool]:
        """Stop and wait for the thread (idempotent); an error when it is too busy."""
        try:
            return self.__m_worker.m_stop(timeout_s)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass
