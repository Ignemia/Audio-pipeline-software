"""KD-014: every API route checks Host and Origin, and no response carries a CORS header."""

import http.client
import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.api import (
    ApiRoute,
    ApiRouter,
    HostOriginGuard,
    HttpControlServerService,
    HttpMethod,
    SimplyVoiceHttpRequestHandler,
)
from src.audio import BrowserAudioStreamService
from src.diagnostics import RuntimeEventCategory
from src.dsp_core import ServiceResult

PATHS = ("/api/probe", "/api/other/nested")
EVIL_HOST = {"Host": "evil.example"}
CROSS_SITE = {"Origin": "https://evil.example"}
FOREIGN_MEDIA = {"Sec-Fetch-Site": "cross-site"}  # an <audio> or <img>: no Origin
MONITOR_PATH = "/api/audio/monitor/stream"
RECORDING_PATH = "/api/recordings/rec_1/audio/raw"
WAV_BYTES = b"RIFF-private-voice"


class TestHttpOriginGuardAllRoutes:
    """Foreign Host/Origin gets 403 on any /api route and verb; same-origin keeps working."""

    @staticmethod
    def c_Start(
        tmp_path: Path, monitor: BrowserAudioStreamService | None = None
    ) -> tuple[HttpControlServerService, int]:
        """Start a loopback server with every verb on PATHS, a page, a stream and a recording."""
        try:
            (tmp_path / "index.html").write_text("<html></html>", encoding="utf-8")
            wav_path = tmp_path / "raw.wav"
            wav_path.write_bytes(WAV_BYTES)
            recordings = MagicMock()
            recordings.m_resolve_audio_file.return_value = ServiceResult.s_Ok(wav_path)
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
                browser_audio_stream=monitor,
                recording_controller=recordings,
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

    @pytest.mark.parametrize("foreign", [EVIL_HOST, CROSS_SITE, FOREIGN_MEDIA])
    def test_live_microphone_stream_is_refused(
        self, tmp_path: Path, foreign: dict[str, str]
    ) -> None:
        """A foreign page neither hears the microphone nor ends the session of the own page."""
        try:
            monitor = BrowserAudioStreamService()
            own_session = monitor.m_begin_session()
            server, port = self.c_Start(tmp_path, monitor)
            try:
                assert self.c_Request(port, "GET", MONITOR_PATH, foreign)[0] == 403
                assert monitor.m_is_session_current(own_session)

                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3.0)
                conn.request("GET", MONITOR_PATH)
                assert conn.getresponse().status == 200
                assert not monitor.m_is_session_current(own_session)
                conn.close()
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("foreign", [EVIL_HOST, CROSS_SITE, FOREIGN_MEDIA])
    def test_recorded_voice_is_refused(self, tmp_path: Path, foreign: dict[str, str]) -> None:
        """A foreign page gets no byte of a recording; the own page gets the file."""
        try:
            server, port = self.c_Start(tmp_path)
            try:
                for headers, status in ((foreign, 403), ({}, 200)):
                    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3.0)
                    conn.request("GET", RECORDING_PATH, headers=headers)
                    resp = conn.getresponse()
                    assert resp.status == status
                    assert (resp.read() == WAV_BYTES) is (status == 200)
                    conn.close()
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

    def test_no_answer_can_be_framed_or_guessed(self, tmp_path: Path) -> None:
        """A foreign page could lay the app under its own buttons and catch the clicks."""
        try:
            monitor = BrowserAudioStreamService()
            server, port = self.c_Start(tmp_path, monitor)
            try:
                for method, path, extra in (
                    ("GET", PATHS[0], {}),
                    ("GET", PATHS[0], EVIL_HOST),
                    ("GET", "/index.html", {}),
                    ("HEAD", "/index.html", {}),
                    ("GET", "/missing.js", {}),
                    ("OPTIONS", PATHS[0], {}),
                    ("GET", RECORDING_PATH, {}),
                    ("GET", MONITOR_PATH, {}),
                ):
                    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3.0)
                    conn.request(method, path, headers=extra)
                    answer = conn.getresponse()
                    policy = answer.getheader("Content-Security-Policy")
                    assert policy == "frame-ancestors 'none'", (method, path)
                    assert answer.getheader("X-Content-Type-Options") == "nosniff", (method, path)
                    conn.close()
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
