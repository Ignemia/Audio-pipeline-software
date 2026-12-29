"""Unit tests verifying the HTTP control server status and MIME mappings."""

import socket
import urllib.request
from pathlib import Path

from src.api import HttpControlServerService, HttpServerStatus, MimeTypeCatalog
from src.api.http_server_constants import HttpServerConstants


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

    def test_status_follows_start_and_stop(self, tmp_path: Path) -> None:
        """A second start keeps the running server; a stopped one reports STOPPED."""
        (tmp_path / "index.html").write_text("<html></html>", encoding="utf-8")
        server = HttpControlServerService(port=0, webapp_dir=tmp_path)
        try:
            assert server.m_start().m_is_ok()
            port = server.m_get_port()
            assert server.m_get_status() == HttpServerStatus.RUNNING

            again = server.m_start()
            assert again.m_is_ok()
            assert again.m_get_message() == HttpServerConstants.MSG_ALREADY_RUNNING
            assert server.m_get_port() == port
            with urllib.request.urlopen(f"{server.m_get_server_url()}/", timeout=5) as page:
                assert page.status == 200

            assert server.m_stop().m_is_ok()
            assert server.m_get_status() == HttpServerStatus.STOPPED
            assert server.m_stop().m_get_message() == HttpServerConstants.MSG_NOT_RUNNING
        except Exception:
            raise
        finally:
            server.m_stop()

    def test_port_held_by_another_program_ends_in_error(self) -> None:
        """The start fails with the port in its message, and the server can be stopped."""
        other_program = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            exclusive = getattr(socket, "SO_EXCLUSIVEADDRUSE", None)  # Windows only
            if exclusive is not None:
                other_program.setsockopt(socket.SOL_SOCKET, exclusive, 1)
            other_program.bind(("127.0.0.1", 0))
            other_program.listen()
            port = other_program.getsockname()[1]
            server = HttpControlServerService(host="127.0.0.1", port=port)
            started = server.m_start()
            assert started.m_is_err()
            assert str(port) in started.m_get_message()
            assert server.m_get_status() == HttpServerStatus.ERROR
            assert not server.m_is_running()
            assert server.m_stop().m_is_ok()
        except Exception:
            raise
        finally:
            other_program.close()

    def test_second_server_is_refused_and_a_restart_gets_the_port_back(
        self, tmp_path: Path
    ) -> None:
        """The first one keeps answering; its port is free at once, also with a page still open."""
        first = HttpControlServerService(port=0, webapp_dir=tmp_path)
        second = restarted = first
        page: socket.socket | None = None
        try:
            (tmp_path / "index.html").write_text("<html></html>", encoding="utf-8")
            assert first.m_start().m_is_ok()
            port = first.m_get_port()
            second = HttpControlServerService(port=port, webapp_dir=tmp_path)
            refused = second.m_start()
            assert refused.m_is_err()
            assert f"Port {port} is already in use" in refused.m_get_message()
            assert second.m_get_status() == HttpServerStatus.ERROR
            with urllib.request.urlopen(f"{first.m_get_server_url()}/", timeout=5) as answer:
                assert answer.status == 200

            page = socket.create_connection(("127.0.0.1", port), timeout=5)
            page.sendall(b"GET / HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
            assert page.recv(12) == b"HTTP/1.1 200"
            assert first.m_stop().m_is_ok()
            restarted = HttpControlServerService(port=port, webapp_dir=tmp_path)
            assert restarted.m_start().m_is_ok()
        except Exception:
            raise
        finally:
            if page is not None:
                page.close()
            for server in (first, second, restarted):
                server.m_stop()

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
