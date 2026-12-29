"""Worker thread stand-in draining WorkerCommandExecutor queues during tests."""

import threading
import time

from src.audio import WorkerCommandExecutor
from tests.support.executor_test_constants import ExecutorTestConstants


class DrainThread:
    """Stand-in for the DSP worker: drains the executor until stopped (or never, if disabled)."""

    def __init__(self, executor: WorkerCommandExecutor, drain: bool = True) -> None:
        """Create drain thread bound to ``executor``."""
        try:
            self.__m_executor: WorkerCommandExecutor = executor
            self.__m_drain: bool = drain
            self.__m_failure: Exception | None = None
            self.__m_stop: threading.Event = threading.Event()
            self.__m_thread: threading.Thread = threading.Thread(
                target=self.__m_run,
                name=ExecutorTestConstants.RESULT_THREAD_NAME,
                daemon=True,
            )
        except Exception:
            raise
        finally:
            pass

    def m_start(self) -> bool:
        """Attach thread as active worker and start thread execution."""
        try:
            self.__m_executor.m_attach_worker(self.__m_thread)
            self.__m_thread.start()
            return True
        except Exception:
            raise
        finally:
            pass

    def m_stop(self) -> bool:
        """Halt the thread and detach the worker; raises when the thread hangs or failed."""
        try:
            try:
                return self.m_halt()
            finally:
                self.__m_executor.m_detach_worker(self.__m_thread)
        except Exception:
            raise
        finally:
            pass

    def m_is_alive(self) -> bool:
        """Report whether background drain thread is alive."""
        try:
            return self.__m_thread.is_alive()
        except Exception:
            raise
        finally:
            pass

    def m_halt(self) -> bool:
        """Stop and join the thread without detaching it (the owner detaches separately)."""
        try:
            self.__m_stop.set()
            self.__m_thread.join(timeout=ExecutorTestConstants.JOIN_S)
            if self.__m_failure is not None:
                raise RuntimeError("the drain thread failed") from self.__m_failure
            assert not self.__m_thread.is_alive(), "the drain thread hangs"
            return True
        except Exception:
            raise
        finally:
            pass

    def m_get_thread(self) -> threading.Thread:
        """Return underlying Thread object."""
        try:
            return self.__m_thread
        except Exception:
            raise
        finally:
            pass

    def __m_run(self) -> bool:
        """Drain executor commands until stop event is signaled."""
        try:
            while not self.__m_stop.is_set():
                if self.__m_drain:
                    self.__m_executor.m_drain()
                time.sleep(ExecutorTestConstants.POLL_S)
            return True
        except Exception as exc:
            self.__m_failure = exc  # m_stop raises it in the test's own thread
            return False
        finally:
            pass
