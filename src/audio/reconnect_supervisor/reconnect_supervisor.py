"""Background reconnect of audio streams that stopped or failed to open (outputs, microphone)."""

from collections.abc import Callable

from src.audio.reconnect_constants import ReconnectConstants
from src.common import WorkerThread
from src.diagnostics import FirstErrorLog, RuntimeEventCategory


class ReconnectSupervisor:
    """Runs a reconnect pass on a daemon thread, backing off while passes have work to do.

    retry_pass performs one pass (over the output sinks or the microphone) and returns how many
    streams needed a reconnect attempt in it
    (0 = every sink was healthy). The wait resets to the base interval after a pass with no
    attempts and doubles, up to the maximum, after any pass that attempted one, whether that
    reopen succeeded or not. So a gone device and a flapping device (reopens, stops again)
    both back off, while a device that stays up after one recovery gives a quiet pass at the
    doubled interval and the wait resets to the base.

    A start after a timed-out stop lets the present thread go on (WorkerThread), so two passes
    never run side by side. Reopening after shutdown is prevented by the pass itself
    (OutputRoutingService.m_shutdown under the write gate).
    """

    def __init__(
        self,
        retry_pass: Callable[[], int],
        base_interval_s: float = ReconnectConstants.BASE_INTERVAL_S,
        max_interval_s: float = ReconnectConstants.MAX_INTERVAL_S,
        thread_name: str = ReconnectConstants.OUTPUT_THREAD_NAME,
    ) -> None:
        """Bind the reconnect pass, the backoff bounds and the thread name."""
        try:
            self.__m_worker: WorkerThread = WorkerThread(thread_name, self.__m_run)
            self.__m_retry_pass: Callable[[], int] = retry_pass
            self.__m_base_s: float = max(
                ReconnectConstants.MIN_INTERVAL_S, float(base_interval_s)
            )
            self.__m_max_s: float = max(self.__m_base_s, float(max_interval_s))
            self.__m_wait_s: float = self.__m_base_s
            self.__m_failures: FirstErrorLog = FirstErrorLog(RuntimeEventCategory.DEVICE)
        except Exception as exc:
            raise RuntimeError(f"Failed initializing ReconnectSupervisor: {exc}") from exc
        finally:
            pass

    def m_tick(self) -> float:
        """Run one reconnect pass and return the wait before the next one.

        Base interval after a pass with no attempts; doubled (capped) after a pass that
        attempted a reconnect or raised.
        """
        try:
            attempted = self.__m_retry_pass()
            self.__m_failures.m_forget()
            if attempted <= 0:
                self.__m_wait_s = self.__m_base_s
            else:
                self.__m_wait_s = self.__m_backed_off()
            return self.__m_wait_s
        except Exception as exc:
            self.__m_failures.m_report(ReconnectConstants.MSG_PASS_FAILED, exc)
            self.__m_wait_s = self.__m_backed_off()
            return self.__m_wait_s
        finally:
            pass

    def __m_backed_off(self) -> float:
        """Return the present wait stretched by the backoff factor, up to the maximum."""
        try:
            stretched = self.__m_wait_s * ReconnectConstants.BACKOFF_FACTOR
            return min(self.__m_max_s, stretched)
        except Exception:
            return self.__m_max_s
        finally:
            pass

    def __m_run(self) -> bool:
        """Thread body: wait, run a pass, repeat until stopped; True on a clean stop."""
        try:
            self.__m_wait_s = self.__m_base_s
            while not self.__m_worker.m_wait_for_stop(self.__m_wait_s):
                self.m_tick()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> bool:
        """Start the daemon thread (idempotent); True when it is running."""
        try:
            return self.__m_worker.m_start().m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_stop(self, timeout_s: float = ReconnectConstants.STOP_TIMEOUT_S) -> bool:
        """Stop the thread and wait for it; False when a pass is still in flight."""
        try:
            return self.__m_worker.m_stop(timeout_s).m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_is_running(self) -> bool:
        """Return True while the thread exists, including one still finishing a pass."""
        try:
            return self.__m_worker.m_is_running()
        except Exception:
            return False
        finally:
            pass
