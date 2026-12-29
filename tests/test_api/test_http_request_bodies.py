"""Bodies that arrive late, do not arrive or do not fit never spoil an answer."""

import socket
import time
from pathlib import Path

import pytest

from src.api import (
    ApiRoute,
    ApiRouteConstants,
    ApiRouter,
    HostOriginGuard,
    HttpControlServerService,
    HttpMethod,
    HttpServerConstants,
)
from src.diagnostics import RuntimeEventCategory
from src.dsp_core import ServiceResult

HOST = "127.0.0.1"
GUARD_TIMEOUT_S = 10.0  # a server that keeps the connection fails the test instead of hanging it
LATE_S = 0.3  # long enough for a server that does not wait for the body to answer and close
PATH = "/api/probe"


class TestHttpRequestBodies:
    """Raw requests, so that the test decides what is sent and when."""

    @staticmethod
    def c_Start(
        folder: Path, keep_alive_timeout_s: float = GUARD_TIMEOUT_S
    ) -> tuple[HttpControlServerService, list[dict[str, object]]]:
        """A running server with one route, and the payloads that reached the route."""
        try:
            (folder / "index.html").write_text("<html></html>", encoding="utf-8")
            seen: list[dict[str, object]] = []

            def _note(
                _params: dict[str, str], payload: dict[str, object]
            ) -> ServiceResult[dict[str, object]]:
                """Remember that the route ran."""
                seen.append(payload)
                return ServiceResult.s_Ok({"ok": True})

            router = ApiRouter()
            for method in (HttpMethod.GET, HttpMethod.PUT):
                router.m_register_route(
                    ApiRoute(method, PATH, _note, RuntimeEventCategory.API)
                )
            server = HttpControlServerService(
                host=HOST,
                port=0,
                webapp_dir=folder,
                api_router=router,
                origin_guard=HostOriginGuard.s_Build(HOST),
                keep_alive_timeout_s=keep_alive_timeout_s,
            )
            started = server.m_start()
            assert started.m_is_ok(), started.m_get_message()
            return server, seen
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Exchange(server: HttpControlServerService, *pieces: bytes) -> bytes:
        """Send the pieces with a pause between them; return all until the server closes."""
        received = b""
        try:
            with socket.create_connection((HOST, server.m_get_port()), GUARD_TIMEOUT_S) as client:
                for number, piece in enumerate(pieces):
                    if number:
                        time.sleep(LATE_S)
                    client.sendall(piece)
                while chunk := client.recv(4096):
                    received += chunk
            return received
        except ConnectionError:
            return received
        finally:
            pass

    def test_a_refusal_reaches_a_client_that_still_sends(self, tmp_path: Path) -> None:
        """The body comes after the refusal is decided; the client still reads the 403."""
        server, seen = self.c_Start(tmp_path)
        try:
            body = b"x" * 200_000
            head = f"PUT {PATH} HTTP/1.1\r\nHost: evil.example\r\nContent-Length: {len(body)}\r\n"
            answer = self.c_Exchange(server, f"{head}\r\n".encode(), body[:1000], body[1000:])
            assert answer.startswith(b"HTTP/1.1 403 ")
            assert HttpServerConstants.MSG_FORBIDDEN.encode() in answer
            assert not seen
        except Exception:
            raise
        finally:
            server.m_stop()

    @pytest.mark.parametrize("target", ["GET /", "HEAD /", "OPTIONS /", f"GET {PATH}"])
    def test_a_body_is_not_the_next_request(self, tmp_path: Path, target: str) -> None:
        """The request after one with an unexpected body gets its own answer."""
        server, seen = self.c_Start(tmp_path)
        try:
            body = b'{"a": 1}'
            first = f"{target} HTTP/1.1\r\nHost: {HOST}\r\nContent-Length: {len(body)}\r\n\r\n"
            last = f"GET {PATH} HTTP/1.1\r\nHost: {HOST}\r\nConnection: close\r\n\r\n"
            answers = self.c_Exchange(server, first.encode() + body + last.encode())
            assert answers.count(b"HTTP/1.1 200 ") == 2, answers
            assert answers.count(b"HTTP/1.1 ") == 2
            assert seen
        except Exception:
            raise
        finally:
            server.m_stop()

    def test_a_body_over_the_limit_is_not_the_next_request(self, tmp_path: Path) -> None:
        """The refusal takes the whole body with it, so the connection stays usable."""
        server, seen = self.c_Start(tmp_path)
        try:
            size = ApiRouteConstants.MAX_BODY_BYTES + 100_000
            first = f"PUT {PATH} HTTP/1.1\r\nHost: {HOST}\r\nContent-Length: {size}\r\n\r\n"
            last = f"GET {PATH} HTTP/1.1\r\nHost: {HOST}\r\nConnection: close\r\n\r\n"
            answers = self.c_Exchange(server, first.encode() + b"x" * size, last.encode())
            assert answers.startswith(b"HTTP/1.1 400 ")
            assert answers.count(b"HTTP/1.1 ") == 2 and b"HTTP/1.1 200 " in answers
            assert len(seen) == 1
        except Exception:
            raise
        finally:
            server.m_stop()

    def test_a_body_without_a_known_end_ends_the_connection(self, tmp_path: Path) -> None:
        """Chunks are not read, so nothing after them may count as a request."""
        server, _seen = self.c_Start(tmp_path)
        try:
            first = f"PUT {PATH} HTTP/1.1\r\nHost: {HOST}\r\nTransfer-Encoding: chunked\r\n\r\n"
            answer = self.c_Exchange(server, first.encode())  # returns only when it is closed
            assert answer.count(b"HTTP/1.1 ") == 1
            assert b"\r\nConnection: close\r\n" in answer
        except Exception:
            raise
        finally:
            server.m_stop()

    @pytest.mark.parametrize(
        ("headers", "body", "status"),
        [
            ("Transfer-Encoding: chunked", b"8\r\n{\"a\": 1}\r\n0\r\n\r\n", 411),
            ("Content-Length: many", b"{}", 400),
            ("Content-Length: -2", b"{}", 400),
            ("Content-Length: 2\r\nContent-Length: 3", b"{}", 400),
        ],
    )
    def test_a_body_of_unknown_length_is_refused(
        self, tmp_path: Path, headers: str, body: bytes, status: int
    ) -> None:
        """It must not count as an empty one: the route would run without its values."""
        server, seen = self.c_Start(tmp_path)
        try:
            head = f"PUT {PATH} HTTP/1.1\r\nHost: {HOST}\r\n{headers}\r\n\r\n"
            answer = self.c_Exchange(server, head.encode() + body)
            assert answer.startswith(f"HTTP/1.1 {status} ".encode())
            assert not seen
        except Exception:
            raise
        finally:
            server.m_stop()

    def test_a_body_that_does_not_arrive_is_refused(self, tmp_path: Path) -> None:
        """Half a body and then silence, or then the end of the client."""
        server, seen = self.c_Start(tmp_path, keep_alive_timeout_s=0.2)
        try:
            head = f"PUT {PATH} HTTP/1.1\r\nHost: {HOST}\r\nContent-Length: 50\r\n\r\n{{"
            answer = self.c_Exchange(server, head.encode())
            assert answer.startswith(b"HTTP/1.1 408 ")
            address = (HOST, server.m_get_port())
            with socket.create_connection(address, GUARD_TIMEOUT_S) as client:
                client.sendall(head.encode())
                client.shutdown(socket.SHUT_WR)
                assert client.recv(4096).startswith(b"HTTP/1.1 400 ")
            assert not seen
        except Exception:
            raise
        finally:
            server.m_stop()
