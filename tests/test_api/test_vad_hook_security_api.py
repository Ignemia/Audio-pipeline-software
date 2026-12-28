"""Security and cap checks of the VAD hook routes on a live HTTP server (T-13003-01)."""

import http.client
import json
import socket

from src.api import (
    ApiRouter,
    HostOriginGuard,
    HttpControlServerService,
    SseClientRegistry,
    VadHookBroadcasterService,
    VadHookConstants,
    VadHookController,
)
from tests.support.fake_voice_activity_source import FakeVoiceActivitySource


class TestVadHookSecurityApi:
    """Foreign Host/Origin is refused on every hook route; the 9th client gets 503."""

    def __m_start(
        self, max_clients: int = 8
    ) -> tuple[HttpControlServerService, VadHookBroadcasterService, int]:
        """Start a server exposing the hook with a Host/Origin guard."""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(("127.0.0.1", 0))
                port = int(s.getsockname()[1])
            src = FakeVoiceActivitySource()
            hook = VadHookBroadcasterService(lambda: [src], SseClientRegistry(max_clients))
            router = ApiRouter()
            VadHookController(hook).m_register_routes(router)
            server = HttpControlServerService(
                host="127.0.0.1",
                port=port,
                api_router=router,
                origin_guard=HostOriginGuard.s_Build("127.0.0.1"),
                streams=(hook,),
            )
            assert server.m_start().m_is_ok()
            return server, hook, port
        except Exception:
            raise
        finally:
            pass

    def __m_request(
        self, port: int, method: str, path: str, headers: dict[str, str], body: str = ""
    ) -> tuple[int, dict[str, str]]:
        """Issue one request and return the status and lower-cased response headers."""
        try:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3.0)
            conn.request(method, path, body=body or None, headers=headers)
            resp = conn.getresponse()
            head = {k.lower(): v for k, v in resp.getheaders()}
            code = resp.status
            if "text/event-stream" not in head.get("content-type", ""):
                resp.read()
            conn.close()
            return code, head
        except Exception:
            raise
        finally:
            pass

    def test_foreign_host_and_origin_are_refused_on_all_hook_routes(self) -> None:
        """DNS-rebinding hosts and cross-site origins get 403 and the hook gains no client."""
        try:
            server, hook, port = self.__m_start()
            try:
                evil = {"Host": "evil.example"}
                cross = {"Origin": "https://evil.example"}
                for path in (VadHookConstants.ROUTE_VAD_STREAM, VadHookConstants.ROUTE_VAD_STATUS):
                    assert self.__m_request(port, "GET", path, evil)[0] == 403
                    assert self.__m_request(port, "GET", path, cross)[0] == 403
                body = json.dumps({"active": True})
                post = VadHookConstants.ROUTE_VAD_TEST
                json_hdr = {"Content-Type": "application/json"}
                assert self.__m_request(port, "POST", post, {**evil, **json_hdr}, body)[0] == 403
                assert self.__m_request(port, "POST", post, {**cross, **json_hdr}, body)[0] == 403
                assert hook.m_get_status_dict()["clients"] == 0
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_stream_has_no_cors_header_and_cap_returns_503(self) -> None:
        """The allowed stream carries no ACAO header; beyond the cap the server answers 503."""
        try:
            server, hook, port = self.__m_start(max_clients=1)
            conns = []
            try:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3.0)
                conn.request("GET", VadHookConstants.ROUTE_VAD_STREAM)
                resp = conn.getresponse()
                conns.append(conn)
                assert resp.status == 200
                assert resp.getheader("Access-Control-Allow-Origin") is None
                retry = f"retry: {VadHookConstants.RETRY_MS}".encode()
                assert resp.readline().strip() == retry
                code, head = self.__m_request(port, "GET", VadHookConstants.ROUTE_VAD_STREAM, {})
                assert code == 503
                assert "access-control-allow-origin" not in head
            finally:
                for c in conns:
                    c.close()
                server.m_stop()
        except Exception:
            raise
        finally:
            pass
