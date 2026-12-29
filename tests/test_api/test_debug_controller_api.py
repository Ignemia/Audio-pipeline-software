"""Integration tests for the /api/debug routes (flag gating, Host guard, tail, mark, samples)."""

import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import pytest

from src.api import (
    ApiRouter,
    DebugController,
    HostOriginGuard,
    HttpControlServerService,
)
from src.api.debug_route_constants import DebugRouteConstants
from src.audio import Float32WavFileWriter
from src.diagnostics import (
    DebugSampleCaptureService,
    DiagnosticsConstants,
    DiagnosticsOptions,
    RuntimeLog,
    TelemetryTraceRecorder,
)
from src.dsp_core import ServiceResult
from tests.support.fake_telemetry_source import FakeTelemetrySource


class TestDebugControllerApi:
    """T-4003-15 / 16 / 25 against a live HttpControlServerService."""

    def __m_start(
        self, tmp_path: Path, dev: bool, telemetry: bool
    ) -> tuple[HttpControlServerService, int]:
        """Start a server with a DebugController for the given flags."""
        try:
            options = DiagnosticsOptions(dev, telemetry, tmp_path / "root")
            RuntimeLog.s_Configure(dev, tmp_path / "root" / "logs", flush_interval_s=300.0)
            capture = DebugSampleCaptureService(
                tmp_path / "root" / "samples", Float32WavFileWriter.s_Write
            )
            trace = TelemetryTraceRecorder(
                FakeTelemetrySource(fresh=True), tmp_path / "root" / "telemetry"
            )
            guard = HostOriginGuard.s_Build("127.0.0.1")
            router = ApiRouter()
            DebugController(
                options=options,
                capture=capture if telemetry else None,
                trace=trace if telemetry else None,
                list_known_taps=lambda: frozenset({"input", "gate", "output"}),
                get_sample_rate=lambda: 48000,
                describe_context=lambda: {"unit": "test"},
                guard=guard,
            ).m_register_routes(router)
            server = HttpControlServerService(
                host="127.0.0.1", port=0, api_router=router, origin_guard=guard
            )
            assert server.m_start().m_is_ok()
            port = server.m_get_port()
            return server, port
        except Exception:
            raise
        finally:
            pass

    def __m_call(
        self,
        port: int,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        host: str | None = None,
    ) -> tuple[int, dict[str, Any]]:
        """Issue a request and return (status, parsed JSON)."""
        try:
            data = json.dumps(body).encode() if body is not None else None
            req = urllib.request.Request(  # noqa: S310
                f"http://127.0.0.1:{port}{path}", data=data, method=method
            )
            if data is not None:
                req.add_header("Content-Type", "application/json")
            if host is not None:
                req.add_header("Host", host)
            try:
                with urllib.request.urlopen(req, timeout=3) as resp:  # noqa: S310
                    return resp.status, json.loads(resp.read())
            except urllib.error.HTTPError as err:
                raw = err.read()
                return err.code, json.loads(raw) if raw else {}
        except Exception:
            raise
        finally:
            pass

    def test_routes_gated_by_flag_and_host(self, tmp_path: Path) -> None:
        """--dev exposes status/tail/mark only; --telemetry exposes samples only; bad Host: 403."""
        try:
            server, port = self.__m_start(tmp_path / "a", True, False)
            try:
                assert self.__m_call(port, "GET", "/api/debug/status")[0] == 200
                assert self.__m_call(port, "GET", "/api/debug/log/tail/5")[0] == 200
                assert self.__m_call(port, "POST", "/api/debug/mark", {"note": "n"})[0] == 200
                assert self.__m_call(port, "GET", "/api/debug/samples")[0] == 404
                forbidden = self.__m_call(port, "GET", "/api/debug/status", host="evil.example")
                assert forbidden[0] == 403
            finally:
                server.m_stop()
                RuntimeLog.s_Shutdown()
            server, port = self.__m_start(tmp_path / "b", False, True)
            try:
                assert self.__m_call(port, "GET", "/api/debug/status")[0] == 200
                assert self.__m_call(port, "GET", "/api/debug/samples")[0] == 200
                assert self.__m_call(port, "GET", "/api/debug/log/tail")[0] == 404
                assert self.__m_call(port, "POST", "/api/debug/mark", {"note": "n"})[0] == 404
            finally:
                server.m_stop()
                RuntimeLog.s_Shutdown()
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_tail_flushes_and_mark_roundtrip(self, tmp_path: Path) -> None:
        """POST mark then GET tail returns the mark entry without waiting for the sync."""
        try:
            server, port = self.__m_start(tmp_path, True, False)
            try:
                status, doc = self.__m_call(
                    port, "POST", "/api/debug/mark", {"note": "repro start"}
                )
                assert status == 200
                assert self.__m_call(port, "POST", "/api/debug/mark", {})[0] == 400
                status, doc = self.__m_call(port, "GET", "/api/debug/log/tail/10")
                entries = doc["data"]["entries"]
                assert status == 200
                marks = [e for e in entries if "repro start" in e]
                assert marks and "PROBE" in marks[0]
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_a_log_that_cannot_be_written_is_said(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Mark and tail name the refused flush, so that old entries do not pass as current."""
        try:
            server, port = self.__m_start(tmp_path, True, False)
            try:
                mark = {"note": "repro start"}
                _status, doc = self.__m_call(port, "POST", "/api/debug/mark", mark)
                assert "warning" not in doc["data"]
                refusal = ServiceResult.s_Err("disk full", data=0)
                monkeypatch.setattr(RuntimeLog, "s_Flush", lambda: refusal)
                _status, doc = self.__m_call(port, "POST", "/api/debug/mark", mark)
                assert doc["data"]["warning"] == "disk full"
                status, doc = self.__m_call(port, "GET", "/api/debug/log/tail/10")
                assert status == 200 and doc["data"]["entries"]
                assert doc["data"]["warning"] == "disk full"
                monkeypatch.undo()
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_dev_routes_refuse_bad_line_counts_and_notes(self, tmp_path: Path) -> None:
        """A line count that is no number and a note over the limit answer 400."""
        try:
            server, port = self.__m_start(tmp_path, True, False)
            try:
                status, doc = self.__m_call(port, "GET", "/api/debug/log/tail/abc")
                assert status == 400
                assert doc["message"] == "lines must be a positive integer"
                note = "n" * DebugRouteConstants.MARK_MAX_CHARS
                assert self.__m_call(port, "POST", "/api/debug/mark", {"note": note})[0] == 200
                status, doc = self.__m_call(port, "POST", "/api/debug/mark", {"note": note + "n"})
                assert status == 400
                assert doc["message"] == DebugRouteConstants.MSG_MARK_REQUIRED
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_capture_refuses_bad_taps_and_seconds(self, tmp_path: Path) -> None:
        """Taps that are no list and seconds that are no number answer 400 and arm nothing."""
        try:
            server, port = self.__m_start(tmp_path, False, True)
            try:
                refused = (
                    ({"taps": "raw"}, DebugRouteConstants.MSG_TAPS_REQUIRED),
                    ({"taps": ["raw"], "seconds": "two"}, DebugRouteConstants.MSG_SECONDS_NUMBER),
                )
                for body, message in refused:
                    status, doc = self.__m_call(port, "POST", "/api/debug/samples", body)
                    assert status == 400, body
                    assert doc["message"] == message, body
                listing = self.__m_call(port, "GET", "/api/debug/samples")[1]
                assert listing["data"]["captures"] == []
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_telemetry_risk_notice_in_status_and_capture_request(self, tmp_path: Path) -> None:
        """/api/debug/status carries the risk notice; a capture request returns a manifest."""
        try:
            server, port = self.__m_start(tmp_path, False, True)
            try:
                _status, doc = self.__m_call(port, "GET", "/api/debug/status")
                data = doc["data"]
                assert (
                    data["flags"]["telemetry_warning"] == DiagnosticsConstants.TELEMETRY_RISK_NOTICE
                )
                code, created = self.__m_call(
                    port,
                    "POST",
                    "/api/debug/samples",
                    {"taps": ["raw", "gate"], "seconds": 2, "label": "api test"},
                )
                assert code == 200
                manifest = created["data"]
                assert manifest["state"] == "ARMED" and manifest["taps"] == ["raw", "gate"]
                assert manifest["warning"] == DiagnosticsConstants.TELEMETRY_RISK_NOTICE
                assert manifest["context"] == {"unit": "test"}
                bad = self.__m_call(port, "POST", "/api/debug/samples", {"taps": ["nope"]})
                assert bad[0] == 400
                again = self.__m_call(
                    port, "POST", "/api/debug/samples", {"taps": ["raw"], "seconds": 2}
                )
                assert again[0] == 400
                code, listing = self.__m_call(port, "GET", "/api/debug/samples")
                assert code == 200 and len(listing["data"]["captures"]) == 1
                cid = manifest["capture_id"]
                assert self.__m_call(port, "GET", f"/api/debug/samples/{cid}")[0] == 200
                assert self.__m_call(port, "GET", "/api/debug/samples/missing-id")[0] == 404
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_log_tail_refuses_digits_that_are_no_number(self, tmp_path: Path) -> None:
        """A superscript two passes str.isdigit but int() cannot read it."""
        try:
            controller = DebugController(
                options=DiagnosticsOptions(True, False, tmp_path / "root"),
                capture=None,
                trace=None,
                list_known_taps=frozenset,
                get_sample_rate=lambda: 48000,
                describe_context=dict,
                guard=HostOriginGuard.s_Build("127.0.0.1"),
            )
            res = controller.m_get_log_tail({DebugRouteConstants.PARAM_LINES: "\u00b2"}, {})
            assert res.m_get_message() == DebugRouteConstants.MSG_LINES_INVALID
        except Exception:
            raise
        finally:
            pass
