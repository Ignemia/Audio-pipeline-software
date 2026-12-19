"""Model routes: Host/Origin guard, HTTP 409 mapping and the executor-routed detector reload."""

import http.client
import json
import socket
import time
from pathlib import Path

import pytest

from src.api import (
    ApiRouter,
    HostOriginGuard,
    HttpControlServerService,
    VadHookBroadcasterService,
)
from src.app import SpeechGateApiWiring
from src.dsp_core import ServiceResult
from src.dsp_graph import AudioGraphService, AudioPipelineService
from tests.support.fake_voice_activity_source import FakeVoiceActivitySource
from tests.support.spy_node_command_executor import SpyNodeCommandExecutor


class TestModelDownloadWiringAndSecurity:
    """The download route is guarded, conflicts are 409 and the reload uses the DSP executor."""

    def __m_start(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, gate_s: float = 0.0
    ) -> tuple[HttpControlServerService, int, list[int], SpyNodeCommandExecutor]:
        """Server with the model routes wired through SpeechGateApiWiring."""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(("127.0.0.1", 0))
                port = int(s.getsockname()[1])
            router = ApiRouter()
            pipeline = AudioPipelineService(graph_service=AudioGraphService())
            reloads: list[int] = []
            monkeypatch.setattr(
                pipeline,
                "m_reload_voice_models",
                lambda _prepared: ServiceResult.s_Ok(reloads.append(1) is None),
            )
            executor = SpyNodeCommandExecutor()
            source = FakeVoiceActivitySource()

            def fetch(dest: Path) -> ServiceResult[str]:
                """Fake fetcher: optional delay, then a stand-in model file."""
                time.sleep(gate_s)
                dest.mkdir(parents=True, exist_ok=True)
                (dest / "silero_vad.onnx").write_bytes(b"x")
                return ServiceResult.s_Ok(str(dest / "silero_vad.onnx"))

            hook = VadHookBroadcasterService(lambda: [source])
            model_path = str(tmp_path / "models" / "silero_vad.onnx")
            assert SpeechGateApiWiring.s_Register(
                router, pipeline, hook, executor, fetch, model_path
            )
            server = HttpControlServerService(
                host="127.0.0.1",
                port=port,
                api_router=router,
                origin_guard=HostOriginGuard.s_Build("127.0.0.1"),
            )
            assert server.m_start().m_is_ok()
            return server, port, reloads, executor
        except Exception:
            raise
        finally:
            pass

    def __m_post(self, port: int, headers: dict[str, str]) -> tuple[int, dict]:
        """POST the download route and decode the JSON answer."""
        try:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3.0)
            conn.request("POST", "/api/models/silero/download", headers=headers)
            resp = conn.getresponse()
            body = json.loads(resp.read().decode("utf-8"))
            conn.close()
            return resp.status, body
        except Exception:
            raise
        finally:
            pass

    def test_foreign_host_and_origin_cannot_start_a_download(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """DNS-rebinding hosts and cross-site origins get 403 and nothing is fetched."""
        try:
            server, port, reloads, executor = self.__m_start(monkeypatch, tmp_path)
            try:
                assert self.__m_post(port, {"Host": "evil.example"})[0] == 403
                assert self.__m_post(port, {"Origin": "https://evil.example"})[0] == 403
                time.sleep(0.2)
                assert reloads == [] and executor.m_calls == 0
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_second_download_is_409_and_reload_goes_through_the_executor(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """409 while running; after success the pipeline reload ran once, via the executor."""
        try:
            server, port, reloads, executor = self.__m_start(monkeypatch, tmp_path, gate_s=0.4)
            try:
                assert self.__m_post(port, {})[0] == 200
                code, body = self.__m_post(port, {})
                assert code == 409 and "already running" in body["message"].lower()
                end = time.monotonic() + 3.0
                while not reloads and time.monotonic() < end:
                    time.sleep(0.02)
                assert reloads == [1] and executor.m_calls == 1
            finally:
                server.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_detectors_are_built_off_the_dsp_thread(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Prepare runs on the caller before the executor gets the (cheap) swap command."""
        try:
            pipeline = AudioPipelineService(graph_service=AudioGraphService())
            executor = SpyNodeCommandExecutor()
            order: list[tuple[str, int]] = []
            monkeypatch.setattr(
                pipeline,
                "m_prepare_voice_models",
                lambda _backend: [order.append(("prepare", executor.m_calls))],
            )
            monkeypatch.setattr(
                pipeline,
                "m_reload_voice_models",
                lambda _prepared: ServiceResult.s_Ok(
                    order.append(("swap", executor.m_calls)) is None
                ),
            )
            assert SpeechGateApiWiring.s_ReloadDetectors(pipeline, executor).m_is_ok()
            assert order == [("prepare", 0), ("swap", 1)]
        except Exception:
            raise
        finally:
            pass
