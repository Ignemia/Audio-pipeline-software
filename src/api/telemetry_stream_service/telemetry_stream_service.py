"""Publisher thread fanning the newest telemetry packet out to every SSE client at 30 Hz."""

import threading
import time
from collections.abc import Callable

from src.api.sse_client_channel import SseClientChannel
from src.api.sse_client_registry import SseClientRegistry
from src.api.sse_packet_serializer import SsePacketSerializer
from src.api.telemetry_stream_constants import TelemetryStreamConstants
from src.dsp_core import ServiceResult
from src.visualizer import ITelemetryPacketSource


class TelemetryStreamService:
    """Serializes once per new packet and broadcasts to all clients without ever blocking."""

    def __init__(
        self,
        source: ITelemetryPacketSource,
        registry: SseClientRegistry | None = None,
        rate_hz: float = TelemetryStreamConstants.STREAM_RATE_HZ,
        clock: Callable[[], float] | None = None,
        wait_fn: Callable[[float], bool] | None = None,
    ) -> None:
        """Bind the packet source, registry and (injectable) clock and wait functions."""
        try:
            self.__m_source: ITelemetryPacketSource = source
            self.__m_registry: SseClientRegistry = (
                registry if registry is not None else SseClientRegistry()
            )
            self.__m_period_s: float = 1.0 / max(1.0, rate_hz)
            self.__m_rate_hz: float = rate_hz
            self.__m_stop: threading.Event = threading.Event()
            self.__m_clock: Callable[[], float] = clock if clock is not None else time.monotonic
            self.__m_wait: Callable[[float], bool] = (
                wait_fn if wait_fn is not None else self.__m_stop.wait
            )
            self.__m_thread: threading.Thread | None = None
            self.__m_lock: threading.Lock = threading.Lock()
            self.__m_seq: int = 0
            self.__m_last_timestamp_ns: int = -1
            self.__m_last_frame: bytes = b""
        except Exception:
            raise
        finally:
            pass

    def m_publish_once(self) -> bool:
        """Read the newest packet; when its timestamp is new, serialize once and broadcast."""
        try:
            res = self.__m_source.m_pop_latest()
            packet = res.m_get_data()
            if res.m_is_err() or packet is None:
                return False
            stamp = packet.m_get_timestamp_ns()
            if stamp == self.__m_last_timestamp_ns:
                return False
            frame = SsePacketSerializer.s_TelemetryFrame(
                packet.m_to_dict(), stamp, self.__m_seq + 1
            )
            if not frame:
                return False
            with self.__m_lock:
                self.__m_seq += 1
                self.__m_last_timestamp_ns = stamp
                self.__m_last_frame = frame
            self.__m_registry.m_broadcast(frame)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_run_loop(self) -> bool:
        """Publish at the configured rate until the wait function reports a stop request."""
        try:
            next_due = self.__m_clock()
            while True:
                self.m_publish_once()
                next_due += self.__m_period_s
                now = self.__m_clock()
                if next_due < now:
                    next_due = now
                if self.__m_wait(next_due - now):
                    return True
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> bool:
        """Start the publisher daemon thread (idempotent)."""
        try:
            if self.__m_thread is not None and self.__m_thread.is_alive():
                return True
            self.__m_stop.clear()
            self.__m_thread = threading.Thread(
                target=self.m_run_loop,
                name=TelemetryStreamConstants.THREAD_NAME,
                daemon=True,
            )
            self.__m_thread.start()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop and join the thread, then close every client channel."""
        try:
            self.__m_stop.set()
            thread = self.__m_thread
            if thread is not None:
                thread.join(TelemetryStreamConstants.STOP_JOIN_TIMEOUT_S)
            self.__m_registry.m_close_all()
            alive = thread is not None and thread.is_alive()
            self.__m_thread = None
            return not alive
        except Exception:
            return False
        finally:
            pass

    def m_open_client(self) -> ServiceResult[SseClientChannel]:
        """Register a client and seed its channel with the newest frame (preamble: handler)."""
        try:
            res = self.__m_registry.m_register(TelemetryStreamConstants.CHANNEL_CAPACITY)
            channel = res.m_get_data()
            if res.m_is_err() or channel is None:
                return res
            with self.__m_lock:
                seed = self.__m_last_frame
            if not seed:
                packet_res = self.__m_source.m_pop_latest()
                packet = packet_res.m_get_data()
                if packet_res.m_is_ok() and packet is not None:
                    seed = SsePacketSerializer.s_TelemetryFrame(
                        packet.m_to_dict(), packet.m_get_timestamp_ns(), self.__m_seq
                    )
            if seed:
                channel.m_push(seed)
            return res
        except Exception as exc:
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
            thread = self.__m_thread
            with self.__m_lock:
                seq = self.__m_seq
            return {
                "clients": self.__m_registry.m_get_client_count(),
                "max_clients": TelemetryStreamConstants.MAX_CLIENTS,
                "seq": seq,
                "dropped": self.__m_registry.m_get_total_dropped(),
                "rate_hz": self.__m_rate_hz,
                "running": thread is not None and thread.is_alive(),
            }
        except Exception:
            return {}
        finally:
            pass

    def m_get_stream_headers(self) -> dict[str, str]:
        """Return the response headers of the SSE stream (no CORS header by decision D7)."""
        try:
            return {
                "Content-Type": TelemetryStreamConstants.CONTENT_TYPE,
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Connection": "close",
                "X-Accel-Buffering": "no",
            }
        except Exception:
            return {}
        finally:
            pass

    def m_get_keepalive_s(self) -> float:
        """Return the idle interval after which the handler writes a keep-alive comment."""
        try:
            return TelemetryStreamConstants.KEEPALIVE_S
        except Exception:
            return 15.0
        finally:
            pass

    def m_get_retry_ms(self) -> int:
        """Return the reconnect hint sent to the client as the SSE retry field."""
        try:
            return TelemetryStreamConstants.RETRY_MS
        except Exception:
            return 1000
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
