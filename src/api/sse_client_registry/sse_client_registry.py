"""Thread-safe set of SSE client channels with a hard cap (used by every SSE stream)."""

import threading
import time

from src.api.sse_client_channel import SseClientChannel
from src.api.sse_stream_constants import SseStreamConstants
from src.api.telemetry_stream_constants import TelemetryStreamConstants
from src.dsp_core import ServiceResult, StatusCode


class SseClientRegistry:
    """Registers, broadcasts to and closes client channels; never blocks the publisher."""

    def __init__(self, max_clients: int = TelemetryStreamConstants.MAX_CLIENTS) -> None:
        """Create an empty registry with the given client cap."""
        try:
            self.__m_max_clients: int = max(1, max_clients)
            self.__m_channels: list[SseClientChannel] = []
            self.__m_lock: threading.Lock = threading.Lock()
        except Exception:
            raise
        finally:
            pass

    def m_register(self, capacity: int) -> ServiceResult[SseClientChannel]:
        """Create a channel; ERROR result when the cap is reached (handler answers HTTP 503)."""
        try:
            with self.__m_lock:
                if len(self.__m_channels) >= self.__m_max_clients:
                    return ServiceResult.s_Err(
                        TelemetryStreamConstants.MSG_CAPACITY, code=StatusCode.ERROR
                    )
                channel = SseClientChannel(capacity)
                self.__m_channels.append(channel)
                return ServiceResult.s_Ok(channel)
        except Exception as exc:
            return ServiceResult.s_Err(f"SSE register failed: {exc}", code=StatusCode.ERROR)
        finally:
            pass

    def m_unregister(self, channel: SseClientChannel) -> bool:
        """Remove and close the channel (idempotent)."""
        try:
            with self.__m_lock:
                if channel in self.__m_channels:
                    self.__m_channels.remove(channel)
            channel.m_close()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_broadcast(self, frame: bytes) -> int:
        """Push the frame to every open channel; return how many accepted it."""
        try:
            with self.__m_lock:
                snapshot = list(self.__m_channels)
            delivered = 0
            for channel in snapshot:
                if channel.m_push(frame):
                    delivered += 1
            return delivered
        except Exception:
            return 0
        finally:
            pass

    def m_get_client_count(self) -> int:
        """Return the number of registered channels."""
        try:
            with self.__m_lock:
                return len(self.__m_channels)
        except Exception:
            return 0
        finally:
            pass

    def m_get_total_dropped(self) -> int:
        """Return frames dropped by overflow across all current channels."""
        try:
            with self.__m_lock:
                snapshot = list(self.__m_channels)
            return sum(channel.m_get_dropped_count() for channel in snapshot)
        except Exception:
            return 0
        finally:
            pass

    def m_close_all(self) -> bool:
        """Close and forget every channel (server shutdown)."""
        try:
            with self.__m_lock:
                snapshot = list(self.__m_channels)
                self.__m_channels.clear()
            for channel in snapshot:
                channel.m_close()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_wait_drained(self, timeout_s: float) -> bool:
        """Block until every channel has handed its queued frames to a handler (or timeout)."""
        try:
            deadline = time.monotonic() + max(0.0, timeout_s)
            while True:
                with self.__m_lock:
                    snapshot = list(self.__m_channels)
                if all(channel.m_get_pending_count() == 0 for channel in snapshot):
                    return True
                if time.monotonic() >= deadline:
                    return False
                time.sleep(SseStreamConstants.DRAIN_POLL_S)
        except Exception:
            return False
        finally:
            pass
