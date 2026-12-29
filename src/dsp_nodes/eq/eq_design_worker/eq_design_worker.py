"""Thread that designs the newest request."""

import threading

from src.common import WorkerThread
from src.dsp_core import DspLog, ServiceResult, StatusCode
from src.dsp_nodes.eq.eq_constants import EqConstants
from src.dsp_nodes.eq.eq_design_slot import EqDesignSlot
from src.dsp_nodes.eq.eq_designer import EqDesigner
from src.dsp_nodes.eq.eq_settings import EqSettings


class EqDesignWorker:
    """Designs off the audio thread; requests that pile up collapse into the newest one.

    Without a thread that takes requests, m_submit designs on the caller's thread. Designs run one
    at a time in the order of their requests, so an older one never replaces a newer one.
    """

    def __init__(self, slot: EqDesignSlot) -> None:
        """Publish into slot."""
        try:
            self.__m_slot: EqDesignSlot = slot
            self.__m_pending: tuple[EqSettings, int] | None = None
            self.__m_failed: tuple[EqSettings, int] | None = None
            self.__m_is_accepting: bool = False
            self.__m_queue_lock: threading.Lock = threading.Lock()
            self.__m_design_lock: threading.Lock = threading.Lock()
            self.__m_wake: threading.Event = threading.Event()
            self.__m_thread: WorkerThread = WorkerThread(EqConstants.WORKER_NAME, self.__m_run)
        except Exception as exc:
            raise RuntimeError("EqDesignWorker failed") from exc
        finally:
            pass

    def __m_open(self) -> bool:
        """Take requests for a new thread."""
        try:
            with self.__m_queue_lock:
                self.__m_is_accepting = True
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_close(self) -> tuple[EqSettings, int] | None:
        """Refuse further requests; return the one nobody has designed."""
        try:
            with self.__m_queue_lock:
                self.__m_is_accepting = False
                request, self.__m_pending = self.__m_pending, None
            return request
        except Exception:
            return None
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Start the thread (idempotent), or keep one that was too busy to stop."""
        try:
            started = self.__m_thread.m_start(self.__m_open)
            if started.m_is_ok():
                return ServiceResult.s_Ok(True)
            if not self.__m_thread.m_is_running():
                left_over = self.__m_close()
                if left_over is not None:
                    self.__m_design(*left_over)
            return started
        except Exception as exc:
            return ServiceResult.s_Err(f"EQ worker start failed: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def m_stop(self) -> ServiceResult[bool]:
        """Stop the thread and drop what it had not reached, so a later start cannot revive it.

        An error means that the thread is still busy; it leaves after its last request.
        """
        try:
            self.__m_thread.m_request_stop()
            with self.__m_queue_lock:
                self.__m_pending = None
            self.__m_wake.set()
            return self.__m_thread.m_stop(EqConstants.WORKER_JOIN_SECONDS)
        except Exception as exc:
            return ServiceResult.s_Err(f"EQ worker stop failed: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def m_is_running(self) -> bool:
        """Return True while the thread is alive."""
        try:
            return self.__m_thread.m_is_running()
        except Exception:
            return False
        finally:
            pass

    def m_submit(self, settings: EqSettings, sample_rate: int) -> bool:
        """Queue the newest request, or design it here when no thread takes it."""
        try:
            with self.__m_queue_lock:
                self.__m_failed = None
                is_queued = self.__m_is_accepting
                if is_queued:
                    self.__m_pending = (settings, sample_rate)
            if is_queued:
                self.__m_wake.set()
                return True
            return self.__m_design(settings, sample_rate)
        except Exception as exc:
            DspLog.s_Error("EQ design request failed", EqConstants.WORKER_NAME, exc=exc)
            return False
        finally:
            pass

    def m_has_failed(self, request: tuple[EqSettings, int]) -> bool:
        """Return True if request was the last design and failed, so that it may be repeated."""
        try:
            return self.__m_failed == request
        except Exception:
            return False
        finally:
            pass

    def __m_design(self, settings: EqSettings, sample_rate: int) -> bool:
        """Design one request and publish it; a failure is logged and keeps the old design."""
        is_published = False
        try:
            with self.__m_design_lock:
                result = EqDesigner.s_Design(settings, sample_rate)
                design = result.m_get_data()
                if result.m_is_err() or design is None:
                    DspLog.s_Error(result.m_get_message(), EqConstants.WORKER_NAME)
                    return False
                is_published = self.__m_slot.m_publish(design)
                return is_published
        except Exception as exc:
            DspLog.s_Error("EQ design failed", EqConstants.WORKER_NAME, exc=exc)
            return False
        finally:
            if not is_published:
                self.__m_failed = (settings, sample_rate)

    def __m_take(self) -> tuple[EqSettings, int] | None:
        """Thread: take the newest request; without one after a stop, refuse further ones."""
        try:
            with self.__m_queue_lock:
                request, self.__m_pending = self.__m_pending, None
                if request is None and not self.__m_thread.m_begin_round():
                    self.__m_is_accepting = False
            return request
        except Exception:
            return None
        finally:
            pass

    def __m_run(self) -> bool:
        """Thread: design whenever woken, until stopped with nothing left to do."""
        try:
            while True:
                request = self.__m_take()
                if request is not None:
                    self.__m_design(*request)
                elif not self.__m_is_accepting:
                    return True
                else:
                    self.__m_wake.wait()
                    self.__m_wake.clear()
        except Exception as exc:
            raise RuntimeError("EqDesignWorker loop failed") from exc
        finally:
            pass
