"""Stand-in for the HTTP server that keeps what the launcher would have served."""

from src.api import ApiRouter, ISseStreamService
from src.dsp_core import ServiceResult, StatusCode


class HttpServerCapture:
    """Takes the place of the HttpControlServerService class; no socket is ever opened."""

    def __init__(self) -> None:
        """Nothing is captured yet."""
        try:
            self.m_router: ApiRouter = ApiRouter()
            self.m_streams: tuple[ISseStreamService, ...] = ()
        except Exception:
            raise
        finally:
            pass

    def __call__(self, **wiring: object) -> "HttpServerCapture":
        """Keep the router and the streams the server is built with."""
        try:
            router = wiring["api_router"]
            streams = wiring["streams"]
            assert isinstance(router, ApiRouter) and isinstance(streams, tuple)
            self.m_router = router
            self.m_streams = streams
            return self
        except Exception:
            raise
        finally:
            pass

    def m_bind(self) -> ServiceResult[bool]:
        """The launcher takes the port first; none is taken here."""
        try:
            return ServiceResult.s_Ok(True)
        except Exception:
            raise
        finally:
            pass

    def m_stop(self) -> ServiceResult[bool]:
        """Nothing to free."""
        try:
            return ServiceResult.s_Ok(True)
        except Exception:
            raise
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Report a failed start, so the launcher stops here."""
        try:
            return ServiceResult.s_Err("Captured, not served", StatusCode.ERROR, False)
        except Exception:
            raise
        finally:
            pass

    def m_is_running(self) -> bool:
        """Never serving."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass
