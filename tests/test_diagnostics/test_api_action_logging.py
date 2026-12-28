"""Integration tests for API action logging in the HTTP handler."""

import json
import socket
import urllib.error
import urllib.request
from pathlib import Path

from src.api import ApiRoute, ApiRouter, HttpControlServerService, HttpMethod
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import ServiceResult


class TestApiActionLogging:
    """T-4003-07: API actions are INFO with --dev, 5xx always ERROR, polling never logged."""

    @staticmethod
    def c_Text(logs: Path) -> str:
        """Return all log text written so far."""
        try:
            return "".join(p.read_text(encoding="utf-8") for p in sorted(logs.glob("run-*.log*")))
        except Exception:
            return ""
        finally:
            pass

    @staticmethod
    def c_Ok(
        _params: dict[str, str], payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Echo the payload."""
        try:
            return ServiceResult.s_Ok(dict(payload), "ok")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    @staticmethod
    def c_Boom(
        _params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Raise to force an HTTP 500 from the router."""
        try:
            raise RuntimeError("controller blew up")
        except RuntimeError:
            raise
        finally:
            pass

    def __m_call(self, port: int, method: str, path: str, body: dict[str, object] | None) -> int:
        """Issue one request and return the HTTP status."""
        try:
            data = json.dumps(body).encode() if body is not None else None
            req = urllib.request.Request(  # noqa: S310
                f"http://127.0.0.1:{port}{path}", data=data, method=method
            )
            if data is not None:
                req.add_header("Content-Type", "application/json")
            try:
                with urllib.request.urlopen(req, timeout=3) as resp:  # noqa: S310
                    return int(resp.status)
            except urllib.error.HTTPError as err:
                return err.code
        except Exception:
            raise
        finally:
            pass

    def __m_run(self, tmp_path: Path, dev: bool) -> str:
        """Run the scripted requests against a live server and return the log text."""
        try:
            with socket.socket() as s:
                s.bind(("127.0.0.1", 0))
                port = int(s.getsockname()[1])
            router = ApiRouter()
            router.m_register_route(
                ApiRoute(
                    HttpMethod.PUT, "/api/nodes/<node_id>", self.c_Ok, RuntimeEventCategory.NODE
                )
            )
            router.m_register_route(
                ApiRoute(
                    HttpMethod.GET,
                    "/api/telemetry/snapshot",
                    self.c_Ok,
                    RuntimeEventCategory.API,
                    is_polled=True,
                )
            )
            router.m_register_route(
                ApiRoute(HttpMethod.GET, "/api/explode", self.c_Boom, RuntimeEventCategory.API)
            )
            logs = tmp_path / "logs"
            RuntimeLog.s_Configure(dev, logs, flush_interval_s=300.0)
            server = HttpControlServerService(host="127.0.0.1", port=port, api_router=router)
            assert server.m_start().m_is_ok()
            try:
                assert self.__m_call(port, "PUT", "/api/nodes/gate", {"thresh": -30.5}) == 200
                assert self.__m_call(port, "GET", "/api/telemetry/snapshot", None) == 200
                assert self.__m_call(port, "GET", "/api/explode", None) == 500
            finally:
                server.m_stop()
            RuntimeLog.s_Flush()
            return self.c_Text(logs)
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_dev_logs_actions_with_category_and_body(self, tmp_path: Path) -> None:
        """With --dev the PUT is INFO NODE with path, status, duration and the full body."""
        try:
            text = self.__m_run(tmp_path, True)
            line = next(ln for ln in text.split("\n") if "PUT /api/nodes/gate" in ln)
            assert " INFO " in line and " NODE " in line
            assert "200" in line and "ms)" in line
            assert "-30.5" in line
            assert "telemetry/snapshot" not in text
            assert "GET /api/explode" in text and " ERROR " in text
        except Exception:
            raise
        finally:
            pass

    def test_without_dev_only_server_errors_are_written(self, tmp_path: Path) -> None:
        """Without --dev the PUT is skipped but the 500 is still written as ERROR."""
        try:
            text = self.__m_run(tmp_path, False)
            assert "PUT /api/nodes/gate" not in text
            assert "GET /api/explode" in text
            assert " ERROR " in text
            assert "controller blew up" in text
        except Exception:
            raise
        finally:
            pass
