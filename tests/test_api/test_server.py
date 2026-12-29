"""Integration tests for live HTTP control server startup, delivery, and shutdown."""

import json
import re
import socket
import socketserver
import struct
import threading
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest

from src.api import (
    HttpAnswerSender,
    HttpControlServerService,
    HttpServerConstants,
    HttpServerStatus,
    SimplyVoiceHttpRequestHandler,
)
from src.diagnostics import RuntimeLog
from tests.support.built_web_page import BuiltWebPage


class TestHttpControlServerLifecycle:
    """Integration test suite verifying live HTTP server startup, delivery, and shutdown."""

    def __m_read_http_response(self, sock: socket.socket) -> bytes:
        """Read one complete Content-Length HTTP/1.1 response from an open socket."""
        try:
            buf = bytearray()
            while b"\r\n\r\n" not in buf:
                chunk = sock.recv(4096)
                if not chunk:
                    return bytes(buf)
                buf.extend(chunk)
            header_end = buf.index(b"\r\n\r\n") + 4
            header_text = buf[:header_end].decode("iso-8859-1")
            length_match = re.search(
                r"Content-Length:\s*(\d+)", header_text, flags=re.IGNORECASE
            )
            content_length = int(length_match.group(1)) if length_match is not None else 0
            while len(buf) < header_end + content_length:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                buf.extend(chunk)
            return bytes(buf)
        except Exception:
            raise
        finally:
            pass

    def test_server_live_lifecycle_and_static_serving(self, tmp_path: Path) -> None:
        """Start server, fetch both pages and their assets over HTTP, and shut down cleanly."""
        try:
            page = BuiltWebPage.s_Make(tmp_path / "dist")
            server = HttpControlServerService(host="127.0.0.1", port=0, webapp_dir=page)

            assert server.m_get_status() == HttpServerStatus.NOT_INITIATED
            assert not server.m_is_running()

            start_res = server.m_start()
            assert start_res.m_is_ok(), f"Server start failed: {start_res.m_get_message()}"
            try:
                assert server.m_get_status() == HttpServerStatus.RUNNING
                assert server.m_is_running()

                port = server.m_get_port()
                assert port > 0
                base_url = server.m_get_server_url()
                assert base_url.endswith(f":{port}")

                req = urllib.request.Request(f"{base_url}/")
                with urllib.request.urlopen(req, timeout=3.0) as resp:
                    assert resp.status == 200
                    assert "text/html" in resp.headers.get("Content-Type", "")
                    body = resp.read().decode("utf-8")
                    assert "<title>Simply Voice" in body
                    assert 'id="ra-workstation-root"' in body

                js_match = re.search(r'src="(/assets/[^"]+\.js)"', body)
                assert js_match is not None, f"Missing JS asset in index.html: {body}"
                req_js = urllib.request.Request(f"{base_url}{js_match.group(1)}")
                with urllib.request.urlopen(req_js, timeout=3.0) as resp:
                    assert resp.status == 200
                    assert "javascript" in resp.headers.get("Content-Type", "")
                    assert "ra-workstation-root" in resp.read().decode("utf-8")

                css_match = re.search(r'href="(/assets/[^"]+\.css)"', body)
                assert css_match is not None, f"Missing CSS asset in index.html: {body}"
                req_css = urllib.request.Request(f"{base_url}{css_match.group(1)}")
                with urllib.request.urlopen(req_css, timeout=3.0) as resp:
                    assert resp.status == 200
                    assert "text/css" in resp.headers.get("Content-Type", "")
                    assert resp.read().decode("utf-8") == BuiltWebPage.STYLE

                req_review = urllib.request.Request(f"{base_url}/review.html")
                with urllib.request.urlopen(req_review, timeout=3.0) as resp:
                    assert resp.status == 200
                    assert "text/html" in resp.headers.get("Content-Type", "")
                    review_body = resp.read().decode("utf-8")
                    assert 'href="index.html#compare"' in review_body
                review_js = re.search(r'src="(/assets/[^"]+\.js)"', review_body)
                assert review_js is not None, f"Missing JS asset in review.html: {review_body}"
                with urllib.request.urlopen(f"{base_url}{review_js[1]}", timeout=3.0) as resp:
                    # The old address only forwards to the Compare tab.
                    assert b"index.html" in resp.read()

                req_head = urllib.request.Request(f"{base_url}/", method="HEAD")
                with urllib.request.urlopen(req_head, timeout=3.0) as resp:
                    assert resp.status == 200
                    assert "no-store" in resp.headers.get("Cache-Control", "")

                req_404 = urllib.request.Request(f"{base_url}/missing_nonexistent_file.xyz")
                with pytest.raises(urllib.error.HTTPError) as exc_info:
                    urllib.request.urlopen(req_404, timeout=3.0)
                assert exc_info.value.code == 404

                stop_res = server.m_stop()
                assert stop_res.m_is_ok(), f"Server stop failed: {stop_res.m_get_message()}"
                assert server.m_get_status() == HttpServerStatus.STOPPED
                assert not server.m_is_running()
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_abrupt_keep_alive_disconnect_emits_no_stderr_traceback(
        self,
        capsys: pytest.CaptureFixture[str],
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """Abrupt TCP RST on idle HTTP/1.1 keep-alive sockets must not print tracebacks."""
        server = HttpControlServerService(
            host="127.0.0.1",
            port=0,
            webapp_dir=BuiltWebPage.s_Make(tmp_path / "dist"),
            keep_alive_timeout_s=5.0,
        )
        handled = threading.Semaphore(0)
        run_request = socketserver.ThreadingMixIn.process_request_thread

        def report_end(mixin: Any, request: Any, client_address: Any) -> None:
            """Handle one connection and report that its thread is through."""
            try:
                run_request(mixin, request, client_address)
            finally:
                handled.release()

        monkeypatch.setattr(socketserver.ThreadingMixIn, "process_request_thread", report_end)
        assert server.m_start().m_is_ok()
        port = server.m_get_port()
        try:
            sockets: list[socket.socket] = []
            for _ in range(2):
                sock = socket.create_connection(("127.0.0.1", port), timeout=3.0)
                sock.sendall(
                    b"GET / HTTP/1.1\r\n"
                    b"Host: 127.0.0.1\r\n"
                    b"Connection: keep-alive\r\n\r\n"
                )
                raw = self.__m_read_http_response(sock)
                assert b"200 OK" in raw
                sockets.append(sock)

            # Force TCP RST (reproduces WinError 10054/10053 when closing a browser window).
            linger = struct.pack("ii", 1, 0)
            for sock in sockets:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, linger)
                sock.close()

            assert all(handled.acquire(timeout=5.0) for _ in sockets)
            with urllib.request.urlopen(f"{server.m_get_server_url()}/", timeout=3.0) as resp:
                assert resp.status == 200

            captured = capsys.readouterr()
            assert captured.err == ""
        except Exception:
            raise
        finally:
            server.m_stop()

    def test_idle_keep_alive_connection_times_out_cleanly(
        self, capsys: pytest.CaptureFixture[str], tmp_path: Path
    ) -> None:
        """Idle HTTP/1.1 keep-alive connections must close cleanly after keep_alive_timeout_s."""
        server = HttpControlServerService(
            host="127.0.0.1",
            port=0,
            webapp_dir=BuiltWebPage.s_Make(tmp_path / "dist"),
            keep_alive_timeout_s=0.15,
        )
        assert server.m_start().m_is_ok()
        port = server.m_get_port()
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=3.0) as sock:
                sock.sendall(
                    b"GET / HTTP/1.1\r\n"
                    b"Host: 127.0.0.1\r\n"
                    b"Connection: keep-alive\r\n\r\n"
                )
                raw = self.__m_read_http_response(sock)
                assert b"200 OK" in raw

                sock.settimeout(10.0)  # less than the 15 s of a server left at its default
                assert sock.recv(1024) == b""  # raises when the server does not hang up

            captured = capsys.readouterr()
            assert captured.err == ""
        except Exception:
            raise
        finally:
            server.m_stop()

    def test_silent_monitor_stream_ends_when_its_client_leaves(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """With no audio nothing is written, so the gone client must be looked for."""
        try:
            finished = threading.Event()
            finish = SimplyVoiceHttpRequestHandler.finish

            def _finish(handler: SimplyVoiceHttpRequestHandler) -> None:
                """Note that the handler is done with its connection."""
                finish(handler)
                finished.set()

            monkeypatch.setattr(SimplyVoiceHttpRequestHandler, "finish", _finish)
            silent = MagicMock()
            silent.m_begin_session.return_value = 1
            silent.m_is_session_current.return_value = True
            silent.m_drop_stale_and_check_chunk.return_value = False
            silent.m_get_stream_headers.return_value = {}
            server = HttpControlServerService(port=0, browser_audio_stream=silent)
            assert server.m_start().m_is_ok()
            try:
                address = ("127.0.0.1", server.m_get_port())
                with socket.create_connection(address, timeout=3.0) as client:
                    client.sendall(
                        b"GET /api/audio/monitor/stream HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n"
                    )
                    assert b"200 OK" in client.recv(1024)
                    assert not finished.is_set()
                assert finished.wait(15.0)
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_answers_send_non_finite_numbers_as_null(self) -> None:
        """A browser cannot parse Infinity or NaN, so no REST answer may carry them."""
        try:
            handler = MagicMock()
            payload: dict[str, object] = {"gain": float("inf"), "levels": [float("nan"), 1.5]}
            assert HttpAnswerSender(handler).m_send_json(200, payload)
            sent = handler.wfile.write.call_args.args[0]
            assert json.loads(sent) == {"gain": None, "levels": [None, 1.5]}
        except Exception:
            raise
        finally:
            pass

    def test_an_answer_that_is_no_json_becomes_a_logged_500(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Without any answer the page waits for its timeout, and nobody learns why."""
        try:
            log_error = MagicMock()
            monkeypatch.setattr(RuntimeLog, "s_Error", log_error)
            handler = MagicMock()
            assert HttpAnswerSender(handler).m_send_json(200, {"device": object()})
            assert handler.send_response.call_args.args == (500,)
            sent = json.loads(handler.wfile.write.call_args.args[0])
            assert sent["message"] == HttpServerConstants.MSG_ANSWER_NOT_JSON
            assert isinstance(log_error.call_args.kwargs["exc"], TypeError)
        except Exception:
            raise
        finally:
            pass

    def test_handler_disconnect_and_write_failure_close_connection(self) -> None:
        """ConnectionAbortedError in handle_one_request and write failures close the socket."""
        try:
            initial_close: bool = False
            handler = object.__new__(SimplyVoiceHttpRequestHandler)
            handler.close_connection = initial_close
            mock_rfile = MagicMock()
            mock_rfile.readline.side_effect = ConnectionAbortedError(
                10053, "An established connection was aborted"
            )
            handler.rfile = mock_rfile
            assert handler.handle_one_request() is False
            assert handler.close_connection is True

            handler_w = MagicMock()
            handler_w.close_connection = initial_close
            handler_w.wfile.write.side_effect = BrokenPipeError("client gone")
            assert HttpAnswerSender(handler_w).m_send_bytes(200, "text/plain", b"hi") is False
            assert handler_w.close_connection is True
        except Exception:
            raise
        finally:
            pass
