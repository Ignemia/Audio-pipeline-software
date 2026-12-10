"""Background reconnect of output sinks whose stream stopped or whose open failed."""

import threading
from collections.abc import Callable

from src.api.output_routing_constants import OutputRoutingConstants


class OutputReconnectSupervisor:
    """Runs a reconnect pass on a daemon thread, backing off while sinks keep failing.

    fn_retry performs one pass and returns how many sinks needed a reconnect (0 = all well).
    The wait resets to the base interval after a quiet pass and doubles, up to the maximum,
    while passes keep finding failed sinks (a device that is gone or flapping).
    """

    def __init__(
        self,
        fn_retry: Callable[[], int],
        base_interval_s: float = OutputRoutingConstants.RECONNECT_BASE_INTERVAL_S,
        max_interval_s: float = OutputRoutingConstants.RECONNECT_MAX_INTERVAL_S,
    ) -> None:
        """Bind the reconnect pass and the backoff bounds."""
        try:
            self.__m_fn_retry: Callable[[], int] = fn_retry
            self.__m_base_s: float = max(0.01, float(base_interval_s))
            self.__m_max_s: float = max(self.__m_base_s, float(max_interval_s))
            self.__m_wait_s: float = self.__m_base_s
            self.__m_stop: threading.Event = threading.Event()
            self.__m_thread: threading.Thread | None = None
        except Exception as exc:
            raise RuntimeError(f"Failed initializing OutputReconnectSupervisor: {exc}") from exc
        finally:
            pass

    def m_tick(self) -> float:
        """Run one reconnect pass and return the wait before the next one."""
        try:
            attempted = self.__m_fn_retry()
            if attempted <= 0:
                self.__m_wait_s = self.__m_base_s
            else:
                self.__m_wait_s = min(self.__m_max_s, self.__m_wait_s * 2.0)
            return self.__m_wait_s
        except Exception:
            self.__m_wait_s = min(self.__m_max_s, self.__m_wait_s * 2.0)
            return self.__m_wait_s
        finally:
            pass

    def __m_run(self) -> bool:
        """Thread body: wait, run a pass, repeat until stopped; True on a clean stop."""
        try:
            wait_s = self.__m_base_s
            while not self.__m_stop.wait(wait_s):
                wait_s = self.m_tick()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> bool:
        """Start the daemon thread; True when it is running."""
        try:
            thread = self.__m_thread
            if thread is not None and thread.is_alive():
                return True
            self.__m_stop.clear()
            self.__m_wait_s = self.__m_base_s
            thread = threading.Thread(
                target=self.__m_run,
                name=OutputRoutingConstants.RECONNECT_THREAD_NAME,
                daemon=True,
            )
            thread.start()
            self.__m_thread = thread
            return True
        except Exception:
            return False
        finally:
            pass

    def m_stop(self, timeout_s: float = OutputRoutingConstants.RECONNECT_STOP_TIMEOUT_S) -> bool:
        """Signal the thread and join it; True when it has ended."""
        try:
            self.__m_stop.set()
            thread = self.__m_thread
            self.__m_thread = None
            if thread is None:
                return True
            thread.join(timeout_s)
            return not thread.is_alive()
        except Exception:
            return False
        finally:
            pass

    def m_is_running(self) -> bool:
        """Return True while the daemon thread is alive."""
        try:
            thread = self.__m_thread
            return thread is not None and thread.is_alive()
        except Exception:
            return False
        finally:
            pass
