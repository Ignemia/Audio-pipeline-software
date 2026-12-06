"""Integration tests for live HTTP control server startup, delivery, and shutdown."""

import re
import socket
import urllib.error
import urllib.request

import pytest

from src.api import HttpControlServerService, HttpServerStatus


class TestHttpControlServerLifecycle:
    """Integration test suite verifying live HTTP server startup, delivery, and shutdown."""

    def __m_get_free_port(self) -> int:
        """Find an available TCP port for testing."""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(("127.0.0.1", 0))
                return int(s.getsockname()[1])
        except Exception:
            raise
        finally:
            pass

    def test_server_live_lifecycle_and_static_serving(self) -> None:
        """Start server, fetch mockup pages over HTTP, and shut down cleanly."""
        try:
            port = self.__m_get_free_port()
            server = HttpControlServerService(host="127.0.0.1", port=port)

            assert server.m_get_status() == HttpServerStatus.NOT_INITIATED
            assert not server.m_is_running()

            start_res = server.m_start()
            assert start_res.m_is_ok(), f"Server start failed: {start_res.m_get_message()}"
            assert server.m_get_status() == HttpServerStatus.RUNNING
            assert server.m_is_running()

            base_url = server.m_get_server_url()

            req = urllib.request.Request(f"{base_url}/")
            with urllib.request.urlopen(req, timeout=3.0) as resp:
                assert resp.status == 200
                assert "text/html" in resp.headers.get("Content-Type", "")
                body = resp.read().decode("utf-8")
                assert "ResonantAudio — Clean Node Pipeline" in body
                assert 'id="ra-workstation-root"' in body

            js_match = re.search(r'src="(/assets/[^"]+\.js)"', body)
            assert js_match is not None, f"Missing Vite JS asset in index.html: {body}"
            req_js = urllib.request.Request(f"{base_url}{js_match.group(1)}")
            with urllib.request.urlopen(req_js, timeout=3.0) as resp:
                assert resp.status == 200
                assert "javascript" in resp.headers.get("Content-Type", "")
                body_js = resp.read().decode("utf-8")
                assert len(body_js) > 1000

            css_match = re.search(r'href="(/assets/[^"]+\.css)"', body)
            assert css_match is not None, f"Missing Vite CSS asset in index.html: {body}"
            req_css = urllib.request.Request(f"{base_url}{css_match.group(1)}")
            with urllib.request.urlopen(req_css, timeout=3.0) as resp:
                assert resp.status == 200
                assert "text/css" in resp.headers.get("Content-Type", "")
                body_css = resp.read().decode("utf-8")
                assert ".ra-workstation" in body_css

            req_review = urllib.request.Request(f"{base_url}/review.html")
            with urllib.request.urlopen(req_review, timeout=3.0) as resp:
                assert resp.status == 200
                assert "text/html" in resp.headers.get("Content-Type", "")

            req_404 = urllib.request.Request(f"{base_url}/missing_nonexistent_file.xyz")
            with pytest.raises(urllib.error.HTTPError) as exc_info:
                urllib.request.urlopen(req_404, timeout=3.0)
            assert exc_info.value.code == 404

            stop_res = server.m_stop()
            assert stop_res.m_is_ok(), f"Server stop failed: {stop_res.m_get_message()}"
            assert server.m_get_status() == HttpServerStatus.STOPPED
            assert not server.m_is_running()
        except Exception:
            raise
        finally:
            pass
