"""ISP protocol shared by every SSE stream served by the HTTP request handler."""

from typing import Protocol

from src.api.sse_client_channel import SseClientChannel
from src.dsp_core import ServiceResult


class ISseStreamService(Protocol):
    """A broadcaster the handler can attach one blocking client thread to."""

    def m_open_client(self) -> ServiceResult[SseClientChannel]:
        """Register a client channel (ERROR result when the client cap is reached)."""
        try:
            return ServiceResult.s_Err("Not implemented")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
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
            return 15.0
        except Exception:
            return 15.0
        finally:
            pass

    def m_get_retry_ms(self) -> int:
        """Return the reconnect hint sent once as the SSE retry field."""
        try:
            return 1000
        except Exception:
            return 1000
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
