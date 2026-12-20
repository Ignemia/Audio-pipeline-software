"""Background reconnect of output sinks whose stream stopped or whose open failed."""

import threading
from collections.abc import Callable

from src.api.output_routing_constants import OutputRoutingConstants


class OutputReconnectSupervisor:
    """Runs a reconnect pass on a daemon thread, backing off while passes have work to do.

    retry_pass performs one pass and returns how many sinks needed a reconnect attempt in it
    (0 = every sink was healthy). The wait resets to the base interval after a pass with no
    attempts and doubles, up to the maximum, after any pass that attempted one, whether that
    reopen succeeded or not. So a gone device and a flapping device (reopens, stops again)
    both back off, while a device that stays up after one recovery gives a quiet pass at the
    doubled interval and the wait resets to the base.

    The thread reference is kept until the thread has really exited, so m_start never spawns
    a second thread while a stopped one is still finishing a pass. Reopening after shutdown
    is prevented by the pass itself (OutputRoutingController.m_shutdown under the write gate).
    """

    def __init__(
        self,
        retry_pass: Callable[[], int],
        base_interval_s: float = OutputRoutingConstants.RECONNECT_BASE_INTERVAL_S,
        max_interval_s: float = OutputRoutingConstants.RECONNECT_MAX_INTERVAL_S,
        thread_name: str = OutputRoutingConstants.RECONNECT_THREAD_NAME,
    ) -> None:
        """Bind the reconnect pass, the backoff bounds and the thread name."""
        try:
            self.__m_thread_name: str = thread_name
            self.__m_retry_pass: Callable[[], int] = retry_pass
            self.__m_base_s: float = max(0.01, float(base_interval_s))
            self.__m_max_s: float = max(self.__m_base_s, float(max_interval_s))
            self.__m_wait_s: float = self.__m_base_s
            self.__m_stop: threading.Event = threading.Event()
            self.__m_thread: threading.Thread | None = None
            self.__m_guard: threading.Lock = threading.Lock()
        except Exception as exc:
            raise RuntimeError(f"Failed initializing OutputReconnectSupervisor: {exc}") from exc
        finally:
            pass

    def m_tick(self) -> float:
        """Run one reconnect pass and return the wait before the next one.

        Base interval after a pass with no attempts; doubled (capped) after a pass that
        attempted a reconnect or raised.
        """
        try:
            attempted = self.__m_retry_pass()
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
                if self.__m_stop.is_set():
                    break
                wait_s = self.m_tick()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> bool:
        """Start the daemon thread; True when it is running.

        False while a stopped thread has not exited yet (a timed-out m_stop): clearing the
        stop event then would revive it next to the new one.
        """
        try:
            with self.__m_guard:
                thread = self.__m_thread
                if thread is not None and thread.is_alive():
                    return not self.__m_stop.is_set()
                self.__m_stop.clear()
                self.__m_wait_s = self.__m_base_s
                thread = threading.Thread(
                    target=self.__m_run,
                    name=self.__m_thread_name,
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
        """Signal the thread and join it; True when it has ended.

        On a timeout the thread reference is kept, so a later m_stop can join it again and
        m_start refuses to start a second thread until it has exited.
        """
        try:
            self.__m_stop.set()
            thread = self.__m_thread
            if thread is None:
                return True
            if thread is not threading.current_thread():
                thread.join(timeout_s)
            if thread.is_alive():
                return False
            with self.__m_guard:
                if self.__m_thread is thread:
                    self.__m_thread = None
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_running(self) -> bool:
        """Return True while the daemon thread is alive and has not been told to stop."""
        try:
            thread = self.__m_thread
            return thread is not None and thread.is_alive() and not self.__m_stop.is_set()
        except Exception:
            return False
        finally:
            pass

    def m_is_alive(self) -> bool:
        """Return True while the daemon thread exists, including one still finishing a pass."""
        try:
            thread = self.__m_thread
            return thread is not None and thread.is_alive()
        except Exception:
            return False
        finally:
            pass
