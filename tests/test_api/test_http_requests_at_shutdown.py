"""Requests that meet the end of the HTTP server."""

import http.client
import threading
import time
from pathlib import Path

from src.api import ApiRoute, ApiRouter, HttpControlServerService, HttpMethod
from src.diagnostics import RuntimeEventCategory
from src.dsp_core import ServiceResult

WAIT_S = 10.0


class TestHttpRequestsAtShutdown:
    """The one in progress is finished, a later one on an open connection is refused."""

    def test_stop_waits_for_a_request_and_refuses_the_next_one(self, tmp_path: Path) -> None:
        """An open connection must not start the microphone again after the app stopped it."""
        entered = threading.Event()
        release = threading.Event()
        calls: list[str] = []

        def Slow(
            _params: dict[str, str], _payload: dict[str, object]
        ) -> ServiceResult[dict[str, object]]:
            """Hold the request until the test lets it go."""
            try:
                entered.set()
                assert release.wait(WAIT_S)
                return ServiceResult.s_Ok({})
            except Exception:
                raise
            finally:
                pass

        def Count(
            _params: dict[str, str], _payload: dict[str, object]
        ) -> ServiceResult[dict[str, object]]:
            """Note that the request reached the controller."""
            try:
                calls.append("start")
                return ServiceResult.s_Ok({})
            except Exception:
                raise
            finally:
                pass

        router = ApiRouter()
        server = HttpControlServerService(port=0, webapp_dir=tmp_path, api_router=router)
        try:
            for path, handler in (("/api/slow", Slow), ("/api/start", Count)):
                router.m_register_route(
                    ApiRoute(HttpMethod.POST, path, handler, RuntimeEventCategory.API)
                )
            assert server.m_start().m_is_ok()
            port = server.m_get_port()
            slow = http.client.HTTPConnection("127.0.0.1", port, timeout=WAIT_S)
            page = http.client.HTTPConnection("127.0.0.1", port, timeout=WAIT_S)
            slow.request("POST", "/api/slow", body=b"{}")
            assert entered.wait(WAIT_S)

            stopping = threading.Thread(target=server.m_stop)
            stopping.start()
            deadline = time.monotonic() + WAIT_S
            status, connection = 200, None
            while status == 200 and time.monotonic() < deadline:
                page.request("POST", "/api/start", body=b"{}")
                answer = page.getresponse()
                status, connection = answer.status, answer.getheader("Connection")
                answer.read()
            assert status == 503 and connection == "close"
            assert stopping.is_alive()
            reached = len(calls)

            release.set()
            assert slow.getresponse().status == 200
            stopping.join(WAIT_S)
            assert not stopping.is_alive() and len(calls) == reached
            slow.close()
            page.close()
        except Exception:
            raise
        finally:
            release.set()
            server.m_stop()
