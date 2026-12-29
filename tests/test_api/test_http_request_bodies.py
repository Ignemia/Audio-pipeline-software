"""Bodies that arrive late, do not arrive or do not fit never spoil an answer."""

import socket
import time
from pathlib import Path

from src.api import (
    ApiRoute,
    ApiRouter,
    HostOriginGuard,
    HttpControlServerService,
    HttpMethod,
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
    def c_Start(folder: Path) -> tuple[HttpControlServerService, list[dict[str, object]]]:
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
            assert b"not allowed" in answer
            assert not seen
        except Exception:
            raise
        finally:
            server.m_stop()
