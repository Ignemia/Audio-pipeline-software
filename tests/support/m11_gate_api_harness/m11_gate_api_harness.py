"""In-process persistent HTTP server harness booted in IMPLEMENTED_ONLY mode."""

import json
import socket
import threading
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from main import DefaultPipelineCatalog
from src.api import (
    ApiRouter,
    DeviceController,
    EngineControlController,
    GraphController,
    HealthController,
    HttpControlServerService,
    ModelController,
    ModelDownloadService,
    ModelDownloadSource,
    RecordingController,
    SettingsController,
    TelemetryController,
    VadHealthReporter,
    VadHookBroadcasterService,
    VadHookController,
)
from src.audio import (
    AudioEngineConfig,
    AudioEngineService,
    BrowserAudioStreamService,
    DeviceDiscoveryService,
    DualTrackRecorderService,
    LoopbackReferenceService,
)
from src.config import (
    LocalJsonSettingsRepository,
    PipelineStateStoreService,
    RuntimeEnvironmentMode,
    RuntimeEnvironmentPolicy,
    SettingsRuntimeHydrator,
)
from src.dsp_core import ServiceResult
from src.dsp_graph import AudioGraphService, AudioPipelineService
from src.dsp_inference import ModelAssetId
from src.visualizer import TelemetryCollectorService
from tests.support.api_mock_loopback_factory import ApiMockLoopbackFactory
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory


class M11GateApiHarness:
    """In-process persistent HTTP server booted in IMPLEMENTED_ONLY mode with mock mic."""

    def __init__(self, cfg_dir: Path, rec_dir: Path) -> None:
        """Boot HTTP control server, engine, graph, and store in IMPLEMENTED_ONLY mode."""
        try:
            self.m_env_policy: RuntimeEnvironmentPolicy = RuntimeEnvironmentPolicy(
                mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY
            )
            self.m_discovery: DeviceDiscoveryService = DeviceDiscoveryService(
                backend=MockAudioBackendProvider()
            )
            self.m_graph: AudioGraphService = DefaultPipelineCatalog.s_BuildGraph(
                env_mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY,
                env_policy=self.m_env_policy,
            )
            self.m_pipeline: AudioPipelineService = AudioPipelineService(
                graph_service=self.m_graph
            )
            self.m_telemetry: TelemetryCollectorService = TelemetryCollectorService()
            self.m_browser_stream: BrowserAudioStreamService = BrowserAudioStreamService(
                chunk_frames=256
            )
            self.m_recorder: DualTrackRecorderService = DualTrackRecorderService(
                storage_dir=rec_dir,
                environment_mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY.value,
            )
            self.m_loopback_factory: ApiMockLoopbackFactory = ApiMockLoopbackFactory()
            self.m_loopback_service: LoopbackReferenceService = LoopbackReferenceService(
                factory=self.m_loopback_factory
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
            self.m_repo: LocalJsonSettingsRepository = LocalJsonSettingsRepository(
                config_dir=cfg_dir
            )
            self.m_state_store: PipelineStateStoreService = PipelineStateStoreService(
                repository=self.m_repo,
                debounce_sec=0.05,
                env_policy=self.m_env_policy,
                graph=self.m_graph,
            )
            assert self.m_state_store.m_initialize().m_is_ok()
            self.m_hydrator: SettingsRuntimeHydrator = SettingsRuntimeHydrator(
                discovery=self.m_discovery,
                graph=self.m_graph,
                pipeline=self.m_pipeline,
                engine=self.m_engine,
                env_policy=self.m_env_policy,
            )
            assert self.m_hydrator.m_hydrate_runtime(
                self.m_state_store.m_get_document_snapshot()
            ).m_is_ok()

            self.m_router: ApiRouter = ApiRouter()
            self.m_recording_ctrl: RecordingController = RecordingController(
                recorder=self.m_recorder,
                engine=self.m_engine,
                pipeline=self.m_pipeline,
                browser_stream=self.m_browser_stream,
            )
            self.m_missing_model: str = str(cfg_dir / "absent" / "silero_vad.onnx")
            HealthController(
                self.m_engine,
                vad_reporter=VadHealthReporter(
                    self.m_pipeline.m_get_voice_activity_sources, self.m_missing_model
                ),
            ).m_register_routes(self.m_router)
            DeviceController(
                self.m_discovery, loopback_service=self.m_loopback_service
            ).m_register_routes(self.m_router)
            EngineControlController(
                self.m_engine,
                self.m_discovery,
                self.m_pipeline,
                self.m_recorder,
                self.m_browser_stream,
                state_store=self.m_state_store,
                env_policy=self.m_env_policy,
            ).m_register_routes(self.m_router)
            GraphController(
                self.m_graph,
                self.m_pipeline,
                state_store=self.m_state_store,
                env_policy=self.m_env_policy,
                engine=self.m_engine,
            ).m_register_routes(self.m_router)
            TelemetryController(self.m_telemetry).m_register_routes(self.m_router)
            SettingsController(
                self.m_state_store,
                self.m_hydrator,
                graph=self.m_graph,
                env_policy=self.m_env_policy,
            ).m_register_routes(self.m_router)
            self.m_model_gate: threading.Event = threading.Event()
            self.m_model_gate.set()
            self.m_model_service: ModelDownloadService = ModelDownloadService(
                {
                    ModelAssetId.SILERO.value: ModelDownloadSource(
                        self.m_fake_fetch, self.m_missing_model
                    )
                }
            )
            ModelController(self.m_model_service).m_register_routes(self.m_router)
            self.m_vad_hook: VadHookBroadcasterService = VadHookBroadcasterService(
                self.m_pipeline.m_get_voice_activity_sources
            )
            VadHookController(self.m_vad_hook).m_register_routes(self.m_router)
            self.m_recording_ctrl.m_register_routes(self.m_router)

            self.m_port: int = self.s_FreePort()
            self.m_server: HttpControlServerService = HttpControlServerService(
                host="127.0.0.1",
                port=self.m_port,
                api_router=self.m_router,
                browser_audio_stream=self.m_browser_stream,
                recording_controller=self.m_recording_ctrl,
                streams=(self.m_vad_hook,),
            )
            assert self.m_server.m_start().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def m_fake_fetch(self, dest: Path) -> ServiceResult[str]:
        """Test fetcher: wait for the gate, then write a stand-in model file (no network)."""
        try:
            self.m_model_gate.wait(3.0)
            dest.mkdir(parents=True, exist_ok=True)
            target = dest / "silero_vad.onnx"
            target.write_bytes(b"fake-model")
            return ServiceResult.s_Ok(str(target))
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    @staticmethod
    def s_FreePort() -> int:
        """Bind ephemeral localhost port and return its number."""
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
            req = urllib.request.Request(url=url, data=raw_bytes, method=method, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=4.0) as resp:
                    return resp.status, json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                return exc.code, json.loads(exc.read().decode("utf-8"))
        except Exception:
            raise
        finally:
            pass

    def m_shutdown(self) -> bool:
        """Stop recorder, audio engine, loopback, state store, and HTTP server cleanly."""
        try:
            if self.m_recorder.m_is_recording():
                self.m_recorder.m_stop_recording()
            self.m_engine.m_stop()
            self.m_loopback_service.m_stop()
            self.m_state_store.m_shutdown()
            self.m_server.m_stop()
            return True
        except Exception:
            raise
        finally:
            pass
