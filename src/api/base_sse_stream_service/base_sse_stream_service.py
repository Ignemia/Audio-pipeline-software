"""HTTP side that every SSE stream service has in common."""

from src.api.sse_stream_constants import SseStreamConstants


class BaseSseStreamService:
    """Headers, keep-alive interval and reconnect hint; a stream overrides what differs."""

    def m_get_stream_headers(self) -> dict[str, str]:
        """Return the SSE headers; without a CORS header other origins cannot read the stream."""
        try:
            return {
                "Content-Type": SseStreamConstants.CONTENT_TYPE,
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
            return SseStreamConstants.KEEPALIVE_S
        except Exception:
            raise
        finally:
            pass

    def m_get_retry_ms(self) -> int:
        """Return the reconnect hint sent to the client as the SSE retry field."""
        try:
            return SseStreamConstants.RETRY_MS
        except Exception:
            raise
        finally:
            pass
