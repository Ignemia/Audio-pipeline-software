"""Publisher thread fanning the newest telemetry packet out to every SSE client at 30 Hz."""

import threading
import time
from collections.abc import Callable

from src.api.api_response_keys import ApiResponseKeys
from src.api.base_sse_stream_service import BaseSseStreamService
from src.api.sse_client_channel import SseClientChannel
from src.api.sse_client_registry import SseClientRegistry
from src.api.sse_packet_serializer import SsePacketSerializer
from src.api.sse_stream_constants import SseStreamConstants
from src.api.telemetry_stream_constants import TelemetryStreamConstants
from src.common import FixedRateLoop, WorkerThread
from src.diagnostics import FirstErrorLog, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode
from src.visualizer import ITelemetryPacketSource


class TelemetryStreamService(BaseSseStreamService):
    """Serializes once per new packet and broadcasts to all clients without ever blocking."""

    def __init__(
        self,
        source: ITelemetryPacketSource,
        registry: SseClientRegistry | None = None,
        rate_hz: float = TelemetryStreamConstants.STREAM_RATE_HZ,
        clock: Callable[[], float] | None = None,
        wait: Callable[[float], bool] | None = None,
    ) -> None:
        """Bind the packet source, registry and (injectable) clock and wait functions."""
        try:
            self.__m_source: ITelemetryPacketSource = source
            self.__m_registry: SseClientRegistry = (
                registry
                if registry is not None
                else SseClientRegistry(SseStreamConstants.MAX_CLIENTS)
            )
            self.__m_period_s: float = 1.0 / max(1.0, rate_hz)
            self.__m_rate_hz: float = rate_hz
            self.__m_worker: WorkerThread = WorkerThread(
                TelemetryStreamConstants.THREAD_NAME, self.m_run_loop
            )
            self.__m_clock: Callable[[], float] = clock if clock is not None else time.monotonic
            self.__m_wait: Callable[[float], bool] = (
                wait if wait is not None else self.__m_worker.m_wait_for_stop
            )
            self.__m_lock: threading.Lock = threading.Lock()
            self.__m_seq: int = 0
            self.__m_last_timestamp_ns: int = -1
            self.__m_failures: FirstErrorLog = FirstErrorLog(RuntimeEventCategory.API)
        except Exception:
            raise
        finally:
            pass

    def m_publish_once(self) -> bool:
        """Read the newest packet; when its timestamp is new, serialize once and broadcast."""
        try:
            res = self.__m_source.m_get_latest()
            packet = res.m_get_data()
            if res.m_is_err() or packet is None:
                return False
            stamp = packet.m_timestamp_ns
            if stamp == self.__m_last_timestamp_ns:
                return False
            frame = SsePacketSerializer.s_TelemetryFrame(
                packet.m_to_dict(), stamp, self.__m_seq + 1
            )
            if not frame:
                self.__m_failures.m_report(TelemetryStreamConstants.MSG_NOT_SERIALIZED)
                return False
            with self.__m_lock:
                self.__m_seq += 1
                self.__m_last_timestamp_ns = stamp
            self.__m_registry.m_broadcast(frame)
            return True
        except Exception as exc:
            self.__m_failures.m_report(TelemetryStreamConstants.MSG_NOT_MEASURED, exc)
            return False
        finally:
            pass

    def __m_publish_if_watched(self) -> bool:
        """Publish while a page is open; without one the packets would be written for nobody."""
        try:
            return self.__m_registry.m_get_client_count() > 0 and self.m_publish_once()
        except Exception:
            raise
        finally:
            pass

    def m_run_loop(self) -> bool:
        """Publish at the configured rate until the wait function reports a stop request."""
        try:
            return FixedRateLoop.s_Run(
                self.__m_publish_if_watched, self.__m_period_s, self.__m_clock, self.__m_wait
            )
        except Exception as exc:
            raise RuntimeError("The telemetry publisher stopped") from exc
        finally:
            pass

    def m_get_route(self) -> str:
        """Return the GET path the stream is served at."""
        try:
            return TelemetryStreamConstants.ROUTE_TELEMETRY_STREAM
        except Exception:
            return ""
        finally:
            pass

    def m_start(self) -> bool:
        """Start the publisher daemon thread (idempotent)."""
        try:
            self.__m_failures.m_forget()
            return self.__m_worker.m_start().m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop the thread, then close every client channel; False when it is still busy."""
        try:
            stopped = self.__m_worker.m_stop(SseStreamConstants.STOP_JOIN_TIMEOUT_S)
            self.__m_registry.m_close_all()
            return stopped.m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_open_client(self) -> ServiceResult[SseClientChannel]:
        """Register a client and seed its channel with the newest frame (preamble: handler)."""
        channel: SseClientChannel | None = None
        try:
            res = self.__m_registry.m_register(SseStreamConstants.CHANNEL_CAPACITY)
            channel = res.m_get_data()
            if res.m_is_err() or channel is None:
                return ServiceResult.s_Err(self.m_get_capacity_message(), StatusCode.ERROR)
            # Read now: the last published frame is from the time of the last open page.
            packet_res = self.__m_source.m_get_latest()
            packet = packet_res.m_get_data()
            if packet_res.m_is_ok() and packet is not None:
                with self.__m_lock:
                    seq = self.__m_seq
                seed = SsePacketSerializer.s_TelemetryFrame(
                    packet.m_to_dict(), packet.m_timestamp_ns, seq
                )
                if seed:
                    channel.m_push(seed)
            return res
        except Exception as exc:
            if channel is not None:
                self.__m_registry.m_unregister(channel)  # the caller never learns of it
            return ServiceResult.s_Err(f"Telemetry stream open failed: {exc}")
        finally:
            pass

    def m_close_client(self, channel: SseClientChannel) -> bool:
        """Unregister a client on disconnect."""
        try:
            return self.__m_registry.m_unregister(channel)
        except Exception:
            return False
        finally:
            pass

    def m_get_status_dict(self) -> dict[str, object]:
        """Return clients, seq, dropped, rate_hz and running for the status endpoint."""
        try:
            with self.__m_lock:
                seq = self.__m_seq
            return {
                ApiResponseKeys.CLIENTS: self.__m_registry.m_get_client_count(),
                ApiResponseKeys.MAX_CLIENTS: SseStreamConstants.MAX_CLIENTS,
                ApiResponseKeys.SEQ: seq,
                ApiResponseKeys.DROPPED: self.__m_registry.m_get_total_dropped(),
                ApiResponseKeys.RATE_HZ: self.__m_rate_hz,
                ApiResponseKeys.RUNNING: self.__m_worker.m_is_running(),
            }
        except Exception as exc:
            raise RuntimeError(f"Stream status unavailable: {exc}") from exc
        finally:
            pass

    def m_get_capacity_message(self) -> str:
        """Return the 503 message used when the client cap is reached."""
        try:
            return TelemetryStreamConstants.MSG_CAPACITY
        except Exception:
            return ""
        finally:
            pass
