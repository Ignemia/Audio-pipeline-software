"""Publisher of the live spectrum that runs the analyzer only while somebody watches."""

import threading
import time
from collections.abc import Callable

from src.api.base_sse_stream_service import BaseSseStreamService
from src.api.spectrum_stream_constants import SpectrumStreamConstants
from src.api.sse_client_channel import SseClientChannel
from src.api.sse_client_registry import SseClientRegistry
from src.api.sse_packet_serializer import SsePacketSerializer
from src.api.sse_stream_constants import SseStreamConstants
from src.common import WorkerThread
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import ServiceResult, StatusCode
from src.visualizer import ISpectrumSource


class SpectrumStreamService(BaseSseStreamService):
    """Broadcasts spectrum pictures; the first client starts the source, the last one stops it.

    One lifecycle lock is held over register and start, and over unregister, count and stop. The
    publisher thread never takes it, so it can be joined inside the lock. Every start makes a
    new WorkerThread; while an old one is still alive no client is accepted.
    """

    def __init__(
        self,
        source: ISpectrumSource,
        registry: SseClientRegistry | None = None,
        rate_hz: float = SpectrumStreamConstants.STREAM_RATE_HZ,
        clock: Callable[[], float] = time.monotonic,
        wait: Callable[[float], bool] | None = None,
    ) -> None:
        """Bind the source and registry; wait (default: the thread's own) paces the loop."""
        try:
            self.__m_source: ISpectrumSource = source
            self.__m_registry: SseClientRegistry = (
                registry if registry is not None else SseClientRegistry()
            )
            self.__m_period_s: float = 1.0 / max(1.0, rate_hz)
            self.__m_clock: Callable[[], float] = clock
            self.__m_wait: Callable[[float], bool] | None = wait
            self.__m_lock: threading.Lock = threading.Lock()
            self.__m_worker: WorkerThread | None = None
            self.__m_publishing: bool = False
            self.__m_accepting: bool = False
            self.__m_seq: int = 0
            self.__m_failure_logged: bool = False
        except Exception:
            raise
        finally:
            pass

    def __m_log_failure(self, message: str, exc: BaseException | None = None) -> bool:
        """Log the first failed picture of a run; the following ones would flood the log."""
        try:
            if self.__m_failure_logged:
                return False
            self.__m_failure_logged = True
            return RuntimeLog.s_Error(message, RuntimeEventCategory.API, exc=exc)
        except Exception:
            return False
        finally:
            pass

    def m_publish_once(self) -> bool:
        """Take one picture from the source and broadcast it; False when there is none."""
        try:
            spectrum = self.__m_source.m_next_frame()
            if spectrum is None:
                return False
            message = SsePacketSerializer.s_SpectrumFrame(spectrum, self.__m_seq + 1)
            if not message:
                self.__m_log_failure(SpectrumStreamConstants.MSG_NOT_SERIALIZED)
                return False
            self.__m_seq += 1
            self.__m_registry.m_broadcast(message)
            return True
        except Exception as exc:
            self.__m_log_failure(SpectrumStreamConstants.MSG_NOT_MEASURED, exc)
            return False
        finally:
            pass

    def __m_run_loop(self, worker: WorkerThread) -> bool:
        """Publisher thread: publish at the configured rate until this worker is stopped."""
        try:
            wait = self.__m_wait if self.__m_wait is not None else worker.m_wait_for_stop
            next_due = self.__m_clock()
            while worker.m_begin_round():
                self.m_publish_once()
                next_due += self.__m_period_s
                now = self.__m_clock()
                if next_due < now:
                    next_due = now
                if wait(next_due - now):
                    break
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_ensure_publishing(self) -> ServiceResult[bool]:
        """Lock held: start the source and then one new thread, unless both already work."""
        try:
            if self.__m_publishing:
                if self.__m_worker is not None and self.__m_worker.m_is_running():
                    return ServiceResult.s_Ok(True)
                self.__m_halt()
            self.__m_failure_logged = False
            if not self.__m_source.m_start():
                return ServiceResult.s_Err(
                    SpectrumStreamConstants.MSG_SOURCE_FAILED, StatusCode.ERROR
                )
            worker = WorkerThread(
                SpectrumStreamConstants.THREAD_NAME, lambda: self.__m_run_loop(worker)
            )
            started = worker.m_start()
            if started.m_is_err():
                self.__m_source.m_stop()
                return started
            self.__m_worker = worker
            self.__m_publishing = True
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return ServiceResult.s_Err(f"Spectrum publisher start failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def __m_halt(self) -> bool:
        """Lock held: stop and join the thread, then stop the source; False when it hangs."""
        try:
            if not self.__m_publishing or self.__m_worker is None:
                return True
            self.__m_publishing = False
            stopped = self.__m_worker.m_stop(SseStreamConstants.STOP_JOIN_TIMEOUT_S)
            source_stopped = self.__m_source.m_stop()
            return stopped.m_is_ok() and source_stopped
        except Exception:
            return False
        finally:
            pass

    def m_get_route(self) -> str:
        """Return the GET path the stream is served at."""
        try:
            return SpectrumStreamConstants.ROUTE_SPECTRUM_STREAM
        except Exception:
            return ""
        finally:
            pass

    def m_start(self) -> bool:
        """Allow clients; nothing runs before the first one arrives."""
        try:
            with self.__m_lock:
                self.__m_accepting = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """Refuse clients, close every channel and stop publishing; False when it hangs."""
        try:
            with self.__m_lock:
                self.__m_accepting = False
                self.__m_registry.m_close_all()
                return self.__m_halt()
        except Exception:
            return False
        finally:
            pass

    def m_open_client(self) -> ServiceResult[SseClientChannel]:
        """Register a client; the first one starts the source and the publisher thread."""
        try:
            with self.__m_lock:
                if not self.__m_accepting:
                    return ServiceResult.s_Err(
                        SpectrumStreamConstants.MSG_STOPPED, StatusCode.ERROR
                    )
                old_thread_hangs = (
                    not self.__m_publishing
                    and self.__m_worker is not None
                    and self.__m_worker.m_is_running()
                )
                if old_thread_hangs:
                    return ServiceResult.s_Err(SpectrumStreamConstants.MSG_BUSY, StatusCode.ERROR)
                registered = self.__m_registry.m_register(SseStreamConstants.CHANNEL_CAPACITY)
                channel = registered.m_get_data()
                if registered.m_is_err() or channel is None:
                    return ServiceResult.s_Err(self.m_get_capacity_message(), StatusCode.ERROR)
                publishing = self.__m_ensure_publishing()
                if publishing.m_is_err():
                    self.__m_registry.m_unregister(channel)
                    RuntimeLog.s_Error(publishing.m_get_message(), RuntimeEventCategory.API)
                    return ServiceResult.s_Err(publishing.m_get_message(), StatusCode.ERROR)
            return registered
        except Exception as exc:
            return ServiceResult.s_Err(f"Spectrum stream open failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_close_client(self, channel: SseClientChannel) -> bool:
        """Unregister a client (harmless when repeated); the last one stops publishing."""
        try:
            with self.__m_lock:
                removed = self.__m_registry.m_unregister(channel)
                if self.__m_registry.m_get_client_count() == 0:
                    self.__m_halt()
            return removed
        except Exception:
            return False
        finally:
            pass

    def m_get_capacity_message(self) -> str:
        """Return the 503 message used when a client is refused."""
        try:
            return SpectrumStreamConstants.MSG_CAPACITY
        except Exception:
            return ""
        finally:
            pass
