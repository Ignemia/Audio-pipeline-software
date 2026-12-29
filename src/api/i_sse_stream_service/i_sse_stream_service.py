"""ISP protocol shared by every SSE stream served by the HTTP request handler."""

from typing import Protocol

from src.api.sse_client_channel import SseClientChannel
from src.api.sse_stream_constants import SseStreamConstants
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult


class ISseStreamService(Protocol):
    """A broadcaster the handler can attach one blocking client thread to."""

    def m_get_route(self) -> str:
        """Return the GET path the stream is served at."""
        try:
            return ""
        except Exception:
            return ""
        finally:
            pass

    def m_start(self) -> bool:
        """Start serving clients; called when the server starts."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """Release every client; called when the server stops or fails to start."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_open_client(self) -> ServiceResult[SseClientChannel]:
        """Register a client channel (ERROR result when the client cap is reached)."""
        try:
            return ServiceResult.s_Err("Not implemented")
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.API)
        finally:
            pass

    def m_close_client(self, channel: SseClientChannel) -> bool:
        """Unregister a client channel on disconnect."""
        try:
            _ = channel
            return False
        except Exception:
            return False
        finally:
            pass

    def m_get_stream_headers(self) -> dict[str, str]:
        """Return the SSE response headers."""
        try:
            return {}
        except Exception:
            return {}
        finally:
            pass

    def m_get_keepalive_s(self) -> float:
        """Return the idle interval after which a keep-alive comment is written."""
        try:
            return SseStreamConstants.KEEPALIVE_S
        except Exception:
            return SseStreamConstants.KEEPALIVE_S
        finally:
            pass

    def m_get_retry_ms(self) -> int:
        """Return the reconnect hint sent once as the SSE retry field."""
        try:
            return SseStreamConstants.RETRY_MS
        except Exception:
            return SseStreamConstants.RETRY_MS
        finally:
            pass

    def m_get_capacity_message(self) -> str:
        """Return the 503 message used when the client cap is reached."""
        try:
            return ""
        except Exception:
            return ""
        finally:
            pass
