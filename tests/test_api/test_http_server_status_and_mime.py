"""Unit tests verifying HTTP control server initial status and MIME mappings."""

from src.api import HttpControlServerService, HttpServerStatus, MimeTypeCatalog


class TestHttpServerStatusAndMime:
    """Test suite verifying default server statuses and MIME mappings."""

    def test_default_initial_state_is_not_initiated(self) -> None:
        """Verify that HttpControlServerService initializes in NOT_INITIATED status."""
        try:
            server = HttpControlServerService()
            assert server.m_get_status() == HttpServerStatus.NOT_INITIATED
            assert not server.m_is_running()
        except Exception:
            raise
        finally:
            pass

    def test_port_outside_the_range_ends_in_error(self) -> None:
        """A port that cannot exist is a failed start, not a server left starting."""
        try:
            server = HttpControlServerService(port=70000)
            assert server.m_start().m_is_err()
            assert server.m_get_status() == HttpServerStatus.ERROR
        except Exception:
            raise
        finally:
            pass

    def test_mime_type_resolution(self) -> None:
        """Verify authoritative MIME mappings for web assets."""
        try:
            assert MimeTypeCatalog.s_GetMimeForExtension(".html") == "text/html; charset=utf-8"
            assert MimeTypeCatalog.s_GetMimeForExtension(".css") == "text/css; charset=utf-8"
            assert (
                MimeTypeCatalog.s_GetMimeForExtension(".js")
                == "application/javascript; charset=utf-8"
            )
            assert (
                MimeTypeCatalog.s_GetMimeForExtension(".json") == "application/json; charset=utf-8"
            )
            assert MimeTypeCatalog.s_GetMimeForExtension(".svg") == "image/svg+xml"
            assert MimeTypeCatalog.s_GetMimeForExtension(".png") == "image/png"
            assert (
                MimeTypeCatalog.s_GetMimeForExtension(".xyz") == "application/octet-stream"
            )
        except Exception:
            raise
        finally:
            pass
