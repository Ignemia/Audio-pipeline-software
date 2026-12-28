"""In-process live HTTP test harness backed by hardware-free mocks."""

import json
import socket
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from main import DefaultPipelineCatalog
from src.api import (
    ApiRouter,
    BrowserAudioStreamService,
    DeviceController,
    EngineControlController,
    GraphController,
    HealthController,
    HttpControlServerService,
    RecordingController,
    TelemetryController,
)
from src.audio import (
    AudioEngineConfig,
    AudioEngineService,
    DeviceDiscoveryService,
    DualTrackRecorderService,
    LoopbackReferenceService,
)
from src.dsp_graph import AudioGraphService, AudioPipelineService
from src.visualizer import TelemetryCollectorService
from tests.support.api_mock_loopback_factory import ApiMockLoopbackFactory
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory


class LiveApiHarness:
    """In-process live HTTP test harness backed by hardware-free mocks."""

    def __init__(self, tmp_path: Path) -> None:
        """Start full workstation HTTP server with mock audio backend and stream."""
        try:
            self.m_discovery: DeviceDiscoveryService = DeviceDiscoveryService(
                backend=MockAudioBackendProvider()
            )
            self.m_graph: AudioGraphService = DefaultPipelineCatalog.s_BuildDefaultGraph()
            self.m_pipeline: AudioPipelineService = AudioPipelineService(
                graph_service=self.m_graph
            )
            self.m_telemetry: TelemetryCollectorService = TelemetryCollectorService()
            self.m_browser_stream: BrowserAudioStreamService = BrowserAudioStreamService(
                chunk_frames=256
            )
            self.m_recorder: DualTrackRecorderService = DualTrackRecorderService(
                storage_dir=tmp_path, environment_mode=""
            )
            self.m_loopback_service: LoopbackReferenceService = LoopbackReferenceService(
                factory=ApiMockLoopbackFactory()
            )
            self.m_stream_factory: MockAudioStreamFactory = MockAudioStreamFactory()
            self.m_engine: AudioEngineService = AudioEngineService(
                pipeline=self.m_pipeline,
                telemetry=self.m_telemetry,
                browser_stream=self.m_browser_stream,
                recorder=self.m_recorder,
                loopback_service=self.m_loopback_service,
                stream_factory=self.m_stream_factory,
                config=AudioEngineConfig(input_device_index=1),
            )
            self.m_router: ApiRouter = ApiRouter()
            self.m_recording_ctrl: RecordingController = RecordingController(
                recorder=self.m_recorder,
                engine=self.m_engine,
                pipeline=self.m_pipeline,
                browser_stream=self.m_browser_stream,
            )
            HealthController(self.m_engine).m_register_routes(self.m_router)
            DeviceController(self.m_discovery).m_register_routes(self.m_router)
            EngineControlController(
                self.m_engine,
                self.m_discovery,
                self.m_pipeline,
                self.m_recorder,
                self.m_browser_stream,
            ).m_register_routes(self.m_router)
            GraphController(self.m_graph, self.m_pipeline).m_register_routes(self.m_router)
            TelemetryController(self.m_telemetry).m_register_routes(self.m_router)
            self.m_recording_ctrl.m_register_routes(self.m_router)

            self.m_port: int = self.s_FreePort()
            self.m_server: HttpControlServerService = HttpControlServerService(
                host="127.0.0.1",
                port=self.m_port,
                api_router=self.m_router,
                browser_audio_stream=self.m_browser_stream,
                recording_controller=self.m_recording_ctrl,
            )
            assert self.m_server.m_start().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FreePort() -> int:
        """Allocate and return free local TCP port."""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(("127.0.0.1", 0))
                return int(s.getsockname()[1])
        except Exception:
            raise
        finally:
            pass

    def m_request_json(
        self,
        method: str,
        path: str,
        body: dict[str, object] | str | None = None,
    ) -> tuple[int, dict[str, Any]]:
        """Issue JSON HTTP request against local harness server."""
        try:
            url = f"http://127.0.0.1:{self.m_port}{path}"
            raw_bytes: bytes | None = None
            headers: dict[str, str] = {}
            if isinstance(body, dict):
                raw_bytes = json.dumps(body).encode("utf-8")
                headers["Content-Type"] = "application/json"
            elif isinstance(body, str):
                raw_bytes = body.encode("utf-8")
                headers["Content-Type"] = "application/json"

            req = urllib.request.Request(url, data=raw_bytes, headers=headers, method=method)
            try:
                with urllib.request.urlopen(req, timeout=5) as resp:
                    return (resp.status, json.loads(resp.read().decode("utf-8")))
            except urllib.error.HTTPError as err:
                return (err.code, json.loads(err.read().decode("utf-8")))
        except Exception:
            raise
        finally:
            pass

    def m_shutdown(self) -> bool:
        """Stop engine and HTTP server."""
        try:
            self.m_engine.m_stop()
            self.m_loopback_service.m_stop()
            self.m_server.m_stop()
            return True
        except Exception:
            raise
        finally:
            pass
