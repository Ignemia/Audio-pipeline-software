"""Integration tests for the SSE telemetry stream route, guard, cap, status and shutdown."""

import json
import socket
import time
import urllib.request

import pytest

from src.api import (
    ApiRouter,
    HostOriginGuard,
    HttpControlServerService,
    SseClientRegistry,
    TelemetryController,
    TelemetryStreamConstants,
    TelemetryStreamService,
)
from src.visualizer import TelemetryCollectorService
from tests.support.fake_telemetry_source import FakeTelemetrySource


class TestTelemetryStreamApi:
    """T-M04-08..11, 14..16 against a live HttpControlServerService."""

    def __m_free_port(self) -> int:
        """Find an available TCP port."""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(("127.0.0.1", 0))
                return int(s.getsockname()[1])
        except Exception:
            raise
        finally:
            pass

    def __m_start(
        self,
        source: FakeTelemetrySource,
        max_clients: int = 8,
        rate_hz: float = 60.0,
    ) -> tuple[HttpControlServerService, TelemetryStreamService, int]:
        """Start a server with a stream service, guard and status route."""
        try:
            port = self.__m_free_port()
            stream = TelemetryStreamService(source, SseClientRegistry(max_clients), rate_hz=rate_hz)
            guard = HostOriginGuard.s_Build("127.0.0.1")
            router = ApiRouter()
            TelemetryController(
                telemetry=TelemetryCollectorService(), stream=stream, guard=guard
            ).m_register_routes(router)
            server = HttpControlServerService(
                host="127.0.0.1",
                port=port,
                api_router=router,
                telemetry_stream=stream,
                origin_guard=guard,
            )
            assert server.m_start().m_is_ok()
            return server, stream, port
        except Exception:
            raise
        finally:
            pass

    def __m_open(self, port: int, host: str | None = None, rcvbuf: int = 0) -> socket.socket:
        """Open a raw client socket and send the stream GET request."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            if rcvbuf:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, rcvbuf)
            sock.settimeout(3.0)
            sock.connect(("127.0.0.1", port))
            host_value = host if host is not None else f"127.0.0.1:{port}"
            req = (
                f"GET {TelemetryStreamConstants.ROUTE_TELEMETRY_STREAM} HTTP/1.1\r\n"
                f"Host: {host_value}\r\nAccept: text/event-stream\r\n\r\n"
            )
            sock.sendall(req.encode("ascii"))
            return sock
        except Exception:
            raise
        finally:
            pass

    def __m_read_until(self, sock: socket.socket, marker: bytes, limit_s: float = 3.0) -> bytes:
        """Read from the socket until the marker appears, EOF, or the time limit."""
        try:
            buf = bytearray()
            end = time.monotonic() + limit_s
            while marker not in buf and time.monotonic() < end:
                try:
                    chunk = sock.recv(65536)
                except TimeoutError:
                    break
                if not chunk:
                    break
                buf.extend(chunk)
            return bytes(buf)
        except Exception:
            raise
        finally:
            pass

    def __m_wait_clients(self, stream: TelemetryStreamService, count: int, limit_s: float) -> bool:
        """Poll the stream status until the client count equals count."""
        try:
            end = time.monotonic() + limit_s
            while time.monotonic() < end:
                if stream.m_get_status_dict()["clients"] == count:
                    return True
                time.sleep(0.02)
            return stream.m_get_status_dict()["clients"] == count
        except Exception:
            raise
        finally:
            pass

    def test_stream_headers_and_first_packet(self) -> None:
        """Content type, no-cache, no CORS header, retry preamble and first data frame < 150 ms."""
        try:
            server, stream, port = self.__m_start(FakeTelemetrySource(fresh=True))
            try:
                assert stream.m_start()
                t0 = time.perf_counter()
                sock = self.__m_open(port)
                raw = self.__m_read_until(sock, b"event: telemetry")
                elapsed = time.perf_counter() - t0
                raw += self.__m_read_until(sock, b"\n\n", 1.0)
                sock.close()
                head, _, body = raw.partition(b"\r\n\r\n")
                head_l = head.decode("iso-8859-1").lower()
                assert head_l.startswith("http/1.1 200")
                assert "content-type: text/event-stream" in head_l
                assert "no-cache" in head_l
                assert "access-control-allow-origin" not in head_l
                assert body.startswith(b"retry: 1000\n\n")
                assert b"event: telemetry" in body
                assert elapsed < 0.15
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_disconnect_unregisters_client(self) -> None:
        """After the client closes, the registered client count returns to 0."""
        try:
            server, stream, port = self.__m_start(FakeTelemetrySource(fresh=True))
            try:
                assert stream.m_start()
                sock = self.__m_open(port)
                self.__m_read_until(sock, b"event: telemetry")
                assert self.__m_wait_clients(stream, 1, 1.0)
                sock.close()
                assert self.__m_wait_clients(stream, 0, 3.0)
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_slow_client_is_disconnected(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A client that stops reading is dropped once the write timeout elapses."""
        try:
            monkeypatch.setattr(TelemetryStreamConstants, "SLOW_CLIENT_TIMEOUT_S", 0.3)
            source = FakeTelemetrySource(fresh=True, payload_bytes=65536)
            server, stream, port = self.__m_start(source, rate_hz=200.0)
            try:
                assert stream.m_start()
                sock = self.__m_open(port, rcvbuf=2048)
                time.sleep(0.2)
                assert self.__m_wait_clients(stream, 0, 0.3 + 3.0)
                sock.close()
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_snapshot_endpoint_unchanged(self) -> None:
        """GET /api/telemetry/snapshot still returns the collector snapshot dictionary."""
        try:
            server, _stream, port = self.__m_start(FakeTelemetrySource(fresh=True))
            try:
                url = f"http://127.0.0.1:{port}/api/telemetry/snapshot"
                with urllib.request.urlopen(url, timeout=3) as resp:  # noqa: S310
                    doc = json.loads(resp.read())
                data = doc["data"]
                assert "output_peak_dbfs" in data and "total_dsp_us" in data
                assert "node_metrics" in data and "headroom_pct" in data
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_foreign_host_gets_403_and_no_cors_header(self) -> None:
        """A foreign Host is refused with 403 and no ACAO header; the stream itself has none."""
        try:
            server, stream, port = self.__m_start(FakeTelemetrySource(fresh=True))
            try:
                assert stream.m_start()
                sock = self.__m_open(port, host="evil.example")
                raw = self.__m_read_until(sock, b"}", 2.0)
                sock.close()
                head = raw.decode("iso-8859-1").lower()
                assert head.startswith("http/1.1 403")
                assert "access-control-allow-origin" not in head
                assert stream.m_get_status_dict()["clients"] == 0
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_second_client_gets_503_and_status_reports_fields(self) -> None:
        """With a cap of 1 the 2nd connection gets 503; the status route reports the fields."""
        try:
            server, stream, port = self.__m_start(FakeTelemetrySource(fresh=True), max_clients=1)
            try:
                assert stream.m_start()
                first = self.__m_open(port)
                self.__m_read_until(first, b"event: telemetry")
                second = self.__m_open(port)
                raw = self.__m_read_until(second, b"}", 2.0)
                second.close()
                assert raw.decode("iso-8859-1").lower().startswith("http/1.1 503")
                url = f"http://127.0.0.1:{port}/api/telemetry/stream/status"
                with urllib.request.urlopen(url, timeout=3) as resp:  # noqa: S310
                    status = json.loads(resp.read())["data"]
                for key in ("clients", "seq", "dropped", "rate_hz", "allowed_hosts"):
                    assert key in status
                assert status["clients"] == 1
                assert "127.0.0.1" in status["allowed_hosts"]
                first.close()
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_server_stop_ends_open_streams(self) -> None:
        """m_stop with an open stream returns within 1 s and the client reads EOF."""
        try:
            server, stream, port = self.__m_start(FakeTelemetrySource(fresh=False, start_stamp=3))
            assert stream.m_start()
            sock = self.__m_open(port)
            self.__m_read_until(sock, b"event: telemetry")
            t0 = time.perf_counter()
            assert server.m_stop().m_is_ok()
            assert time.perf_counter() - t0 < 1.0
            sock.settimeout(2.0)
            tail = b""
            end = time.monotonic() + 2.0
            while time.monotonic() < end:
                chunk = sock.recv(65536)
                if not chunk:
                    break
                tail += chunk
            else:
                raise AssertionError("stream did not reach EOF")
            sock.close()
        except Exception:
            raise
        finally:
            pass
