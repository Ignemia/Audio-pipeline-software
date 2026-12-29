"""One background thread that can be stopped and started again without ever running twice."""

import threading
from collections.abc import Callable

from src.dsp_core import DspLog, ServiceResult, StatusCode


class WorkerThread:
    """The body loops while m_begin_round() is True; it is never called on the audio thread.

    A body with a fixed rhythm loops until m_wait_for_stop(seconds) is True instead.

    A stop that takes too long keeps the thread. The next start then takes the stop request back,
    so the thread works on, or waits for it when it has already decided to leave.
    Starts and stops from several threads take turns; the body only uses m_request_stop.
    """

    LEAVE_TIMEOUT_S: float = 1.0
    MSG_STILL_RUNNING: str = "The background thread did not stop in time"
    MSG_ENDED_BADLY: str = "A background thread ended with an error"

    def __init__(
        self, name: str, body: Callable[[], object], is_daemon: bool = True
    ) -> None:
        """Nothing runs until m_start; the process waits for a thread that is not a daemon."""
        try:
            self.__m_name: str = name
            self.__m_body: Callable[[], object] = body
            self.__m_is_daemon: bool = is_daemon
            self.__m_guard: threading.Lock = threading.Lock()  # short; the body takes it too
            self.__m_lifecycle: threading.Lock = threading.Lock()  # one start or stop at a time
            self.__m_thread: threading.Thread | None = None
            self.__m_stop_wanted: threading.Event = threading.Event()
            self.__m_is_leaving: bool = False
        except Exception as exc:
            raise RuntimeError("Failed to initialize WorkerThread") from exc
        finally:
            pass

    def m_begin_round(self) -> bool:
        """Body: call before every round. False marks the thread as leaving: the body returns.

        This changes state. After one False a later m_start waits for the end of this thread
        instead of taking the stop back; to only look, use m_is_stop_requested.
        """
        try:
            with self.__m_guard:
                if self.__m_stop_wanted.is_set():
                    self.__m_is_leaving = True
                return not self.__m_is_leaving
        except Exception:
            return False
        finally:
            pass

    def m_is_stop_requested(self) -> bool:
        """Return True while a stop is asked for; changes nothing."""
        try:
            return self.__m_stop_wanted.is_set()
        except Exception:
            return True
        finally:
            pass

    def m_wait_for_stop(self, seconds: float) -> bool:
        """Body: rest between two rounds; True (at once) when the body has to return."""
        try:
            self.__m_stop_wanted.wait(max(0.0, seconds))
            return not self.m_begin_round()
        except Exception:
            return True
        finally:
            pass

    def __m_main(self) -> bool:
        """Run the body once and mark the thread as leaving; log an error or a False answer."""
        try:
            if self.__m_body() is False:  # only False: other answers are the body's own
                DspLog.s_Error(self.MSG_ENDED_BADLY, self.__m_name)
                return False
            return True
        except Exception as exc:
            DspLog.s_Error(self.MSG_ENDED_BADLY, self.__m_name, exc=exc)
            return False
        finally:
            with self.__m_guard:
                self.__m_is_leaving = True

    def m_is_running(self) -> bool:
        """Return True while the thread lives."""
        try:
            return self.__m_thread is not None and self.__m_thread.is_alive()
        except Exception:
            return False
        finally:
            pass

    def m_start(self, prepare: Callable[[], object] | None = None) -> ServiceResult[bool]:
        """Start the thread (idempotent); prepare runs before a new thread only.

        Data is True for a new thread and False when the present one goes on.
        """
        try:
            with self.__m_lifecycle:  # the end of a stop and the start of a thread never mix
                with self.__m_guard:
                    goes_on = self.m_is_running() and not self.__m_is_leaving
                    if goes_on:
                        self.__m_stop_wanted.clear()
                if goes_on:
                    return ServiceResult.s_Ok(False, "")
                if self.__m_thread is not None:
                    self.__m_thread.join(self.LEAVE_TIMEOUT_S)
                if self.m_is_running():
                    return ServiceResult.s_Err(self.MSG_STILL_RUNNING, StatusCode.ERROR, False)
                if prepare is not None:
                    prepare()
                with self.__m_guard:
                    self.__m_stop_wanted.clear()
                    self.__m_is_leaving = False
                thread = threading.Thread(
                    target=self.__m_main, name=self.__m_name, daemon=self.__m_is_daemon
                )
                thread.start()
                self.__m_thread = thread  # only now: a thread that never ran cannot be joined
                return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_request_stop(self) -> bool:
        """Ask the body to return without waiting; the body may call this itself."""
        try:
            with self.__m_guard:
                self.__m_stop_wanted.set()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_stop(self, timeout_s: float) -> ServiceResult[bool]:
        """Ask the body to return and wait for it (idempotent); an error when it is too busy."""
        try:
            with self.__m_lifecycle:
                self.m_request_stop()
                if self.__m_thread is not None:
                    self.__m_thread.join(timeout_s)
                if self.m_is_running():
                    return ServiceResult.s_Err(self.MSG_STILL_RUNNING, StatusCode.ERROR, False)
                self.__m_thread = None
                return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass
