"""XSEC-13: open connections are limited and a request has a total time limit."""

import socket
from pathlib import Path

import pytest

from src.api import DeadlineSocketReader, HttpControlServerService, HttpServerConstants

GUARD_TIMEOUT_S = 10.0  # a server that keeps the connection fails the test instead of hanging it


class TestHttpConnectionLimits:
    """A slow or greedy client cannot hold threads without end."""

    @staticmethod
    def s_Start(folder: Path) -> tuple[HttpControlServerService, int]:
        """A running server on a free port."""
        try:
            with socket.socket() as probe:
                probe.bind((HttpServerConstants.DEFAULT_HOST, 0))
                port = probe.getsockname()[1]
            server = HttpControlServerService(port=port, webapp_dir=folder)
            started = server.m_start()
            assert started.m_is_ok(), started.m_get_message()
            return server, port
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Connect(port: int) -> socket.socket:
        """A raw client connection."""
        try:
            return socket.create_connection(
                (HttpServerConstants.DEFAULT_HOST, port), timeout=GUARD_TIMEOUT_S
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_ReadToEnd(client: socket.socket) -> bytes:
        """What the server sends until it closes the connection."""
        received = b""
        try:
            while chunk := client.recv(4096):
                received += chunk
            return received
        except ConnectionError:
            return received
        finally:
            pass

    def test_a_connection_over_the_limit_is_closed(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The first connection holds the only slot."""
        try:
            monkeypatch.setattr(HttpServerConstants, "MAX_OPEN_CONNECTIONS", 1)
            server, port = self.s_Start(tmp_path)
            try:
                with self.s_Connect(port) as first, self.s_Connect(port) as second:
                    assert self.s_ReadToEnd(second) == b""
                    first.sendall(b"GET / HTTP/1.1\r\nHost: a\r\nConnection: close\r\n\r\n")
                    assert self.s_ReadToEnd(first).startswith(b"HTTP/1.1 ")
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_a_request_out_of_time_is_closed(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Half a request and then silence: closed long before the idle timeout."""
        try:
            monkeypatch.setattr(HttpServerConstants, "REQUEST_TIMEOUT_SECONDS", 0.0)
            server, port = self.s_Start(tmp_path)
            try:
                with self.s_Connect(port) as client:
                    client.sendall(b"GET /")
                    assert self.s_ReadToEnd(client) == b""
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_the_time_of_a_request_counts_all_reads(self) -> None:
        """Bytes that keep coming do not move the deadline; a new request gets a new one."""
        try:
            now = [100.0]
            server_end, client_end = socket.socketpair()
            with server_end, client_end:
                reader = DeadlineSocketReader(server_end, 15.0, 30.0, clock=lambda: now[0])
                buffer = bytearray(1)
                client_end.sendall(b"abc")
                assert reader.readinto(buffer) == 1
                now[0] += 29.0
                assert reader.readinto(buffer) == 1
                assert server_end.gettimeout() == 15.0
                now[0] += 1.0
                with pytest.raises(TimeoutError):
                    reader.readinto(buffer)
                reader.m_begin_request()
                assert reader.readinto(buffer) == 1
        except Exception:
            raise
        finally:
            pass
