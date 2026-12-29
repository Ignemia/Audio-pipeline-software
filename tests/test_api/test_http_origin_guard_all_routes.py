"""KD-014: every API route checks Host and Origin, and no response carries a CORS header."""

import http.client
import json
from pathlib import Path

import pytest

from src.api import (
    ApiRoute,
    ApiRouter,
    HostOriginGuard,
    HttpControlServerService,
    HttpMethod,
    SimplyVoiceHttpRequestHandler,
)
from src.diagnostics import RuntimeEventCategory
from src.dsp_core import ServiceResult

PATHS = ("/api/probe", "/api/other/nested")
EVIL_HOST = {"Host": "evil.example"}
CROSS_SITE = {"Origin": "https://evil.example"}


class TestHttpOriginGuardAllRoutes:
    """Foreign Host/Origin gets 403 on any /api route and verb; same-origin keeps working."""

    @staticmethod
    def c_Start(tmp_path: Path) -> tuple[HttpControlServerService, int]:
        """Start a loopback server with one GET, one POST route and one static page."""
        try:
            (tmp_path / "index.html").write_text("<html></html>", encoding="utf-8")
            router = ApiRouter()
            for path in PATHS:
                for method in (HttpMethod.GET, HttpMethod.POST, HttpMethod.PUT, HttpMethod.DELETE):
                    router.m_register_route(
                        ApiRoute(
                            method,
                            path,
                            lambda _p, _b: ServiceResult.s_Ok({"ok": True}),
                            RuntimeEventCategory.API,
                        )
                    )
            server = HttpControlServerService(
                host="127.0.0.1",
                port=0,
                webapp_dir=tmp_path,
                api_router=router,
                origin_guard=HostOriginGuard.s_Build("127.0.0.1"),
            )
            assert server.m_start().m_is_ok()
            port = server.m_get_port()
            return server, port
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Request(
        port: int, method: str, path: str, headers: dict[str, str]
    ) -> tuple[int, dict[str, str]]:
        """Issue one request and return status and lower-cased response headers."""
        try:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3.0)
            conn.request(method, path, body=b"{}" if method != "GET" else None, headers=headers)
            resp = conn.getresponse()
            resp.read()
            head = {k.lower(): v for k, v in resp.getheaders()}
            conn.close()
            return resp.status, head
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("method", ["GET", "POST", "PUT", "DELETE"])
    @pytest.mark.parametrize("path", PATHS)
    def test_foreign_host_and_origin_are_refused(
        self, tmp_path: Path, method: str, path: str
    ) -> None:
        """A DNS-rebinding host or a page of another site cannot call any API route."""
        try:
            server, port = self.c_Start(tmp_path)
            try:
                json_hdr = {"Content-Type": "application/json"}
                for extra in (EVIL_HOST, CROSS_SITE):
                    code, head = self.c_Request(port, method, path, {**json_hdr, **extra})
                    assert code == 403 and "access-control-allow-origin" not in head
                code, _ = self.c_Request(port, method, path, json_hdr)
                assert code == 200
                same_site = {"Origin": f"http://localhost:{port}", **json_hdr}
                assert self.c_Request(port, method, path, same_site)[0] == 200
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_refused_api_call_does_not_name_streams(self, tmp_path: Path) -> None:
        """The refusal of an ordinary route speaks of no streaming endpoint."""
        try:
            server, port = self.c_Start(tmp_path)
            try:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3.0)
                conn.request("GET", PATHS[0], headers=EVIL_HOST)
                message = json.loads(conn.getresponse().read())["message"]
                conn.close()
                assert "stream" not in message.lower()
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_options_allows_every_verb_the_handler_answers(self, tmp_path: Path) -> None:
        """The Allow header lists each do_<VERB> method of the handler, HEAD among them."""
        try:
            server, port = self.c_Start(tmp_path)
            try:
                allow = self.c_Request(port, "OPTIONS", PATHS[0], {})[1]["allow"]
                handled = {
                    name.removeprefix("do_")
                    for name in dir(SimplyVoiceHttpRequestHandler)
                    if name.startswith("do_")
                }
                assert set(allow.split(", ")) == handled
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_no_response_has_a_cors_header(self, tmp_path: Path) -> None:
        """JSON, static page, error answers and pre-flights carry no Access-Control header."""
        try:
            server, port = self.c_Start(tmp_path)
            try:
                for method, path in (
                    ("GET", PATHS[0]),
                    ("GET", "/index.html"),
                    ("GET", "/api/missing"),
                    ("OPTIONS", PATHS[0]),
                    ("OPTIONS", "/index.html"),
                ):
                    code, head = self.c_Request(port, method, path, {})
                    assert code in (200, 404), (method, path, code)
                    assert not [k for k in head if k.startswith("access-control-")], head
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            pass
