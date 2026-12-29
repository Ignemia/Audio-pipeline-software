"""The app's HTTP server in the test process, on mock sound devices and temporary folders."""

import json
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from src.api import (
    ApiRouter,
    DeviceController,
    EngineControlController,
    GlobalSettingsController,
    HardwareController,
    HealthController,
    HostOriginGuard,
    HttpControlServerService,
    ModelController,
    ModelDownloadService,
    ModelDownloadSource,
    OutputRoutingController,
    RecordingController,
    SpeakerCaptureSwitch,
    TelemetryController,
    TelemetryStreamService,
    VadHealthReporter,
    VadHookBroadcasterService,
    VadHookController,
)
from src.app import DefaultPipelineCatalog
from src.app.device_routing_parts import DeviceRoutingParts
from src.app.graph_api_wiring import GraphApiWiring
from src.app.part_stopper import PartStopper
from src.app.settings_api_wiring import SettingsApiWiring
from src.app.speech_gate_api_wiring import SpeechGateApiWiring
from src.audio import (
    AudioEngineConfig,
    AudioEngineService,
    BrowserAudioStreamService,
    DeviceDiscoveryService,
    DualTrackRecorderService,
    InputReconnectPass,
    LoopbackReferenceService,
)
from src.config import (
    DefaultDocumentSource,
    GlobalSettingsApplyService,
    OutputRoutingService,
    PipelineStateStoreService,
    RuntimeEnvironmentMode,
    RuntimeEnvironmentPolicy,
    SettingsRuntimeHydrator,
)
from src.dsp_core import ServiceResult
from src.dsp_graph import AudioGraphService, AudioPipelineService
from src.dsp_inference import ModelAssetId
from src.hardware import HardwareFactReader, HardwareReportService
from src.visualizer import TelemetryCollectorService
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.mock_loopback_factory import MockLoopbackFactory
from tests.support.refusing_settings_repository import RefusingSettingsRepository
from tests.support.swappable_command_executor import SwappableCommandExecutor


class ApiHarness:
    """Wires the parts like ApplicationLauncher, with every part open to the test.

    Unlike the app it does not start the engine or the reconnect threads by itself, takes the
    speech gate model from a fake download and leaves out the denoise status, which looks for
    the real graphics card.
    """

    HOST: str = "127.0.0.1"
    REQUEST_TIMEOUT_S: float = 20.0
    FEED_TIMEOUT_S: float = 20.0
    MODEL_GATE_TIMEOUT_S: float = 20.0
    MIC_INDEX: int = 1

    def __init__(
        self,
        config_dir: Path,
        rec_dir: Path,
        mode: RuntimeEnvironmentMode = RuntimeEnvironmentMode.IMPLEMENTED_ONLY,
        backend: MockAudioBackendProvider | None = None,
        write_lock: "threading.RLock | None" = None,
        env_policy: RuntimeEnvironmentPolicy | None = None,
    ) -> None:
        """Load the settings of config_dir and serve them; recordings go to rec_dir."""
        try:
            self.m_env_policy: RuntimeEnvironmentPolicy = (
                env_policy or DefaultPipelineCatalog.s_BuildPolicy(mode)
            )
            self.m_backend: MockAudioBackendProvider = (
                backend if backend is not None else MockAudioBackendProvider()
            )
            self.m_discovery: DeviceDiscoveryService = DeviceDiscoveryService(
                backend=self.m_backend
            )
            self.m_discovery.m_scan_devices()
            self.m_graph: AudioGraphService = DefaultPipelineCatalog.s_BuildGraph(
                self.m_env_policy
            )
            self.m_pipeline: AudioPipelineService = AudioPipelineService(
                graph_service=self.m_graph
            )
            self.m_telemetry: TelemetryCollectorService = TelemetryCollectorService()
            self.m_browser_stream: BrowserAudioStreamService = BrowserAudioStreamService(
                chunk_frames=256
            )
            self.m_recorder: DualTrackRecorderService = DualTrackRecorderService(
                storage_dir=rec_dir, environment_mode=mode
            )
            self.m_loopback_service: LoopbackReferenceService = LoopbackReferenceService(
                factory=MockLoopbackFactory()
            )
            self.m_stream_factory: MockAudioStreamFactory = MockAudioStreamFactory()
            self.m_engine: AudioEngineService = AudioEngineService(
                pipeline=self.m_pipeline,
                telemetry=self.m_telemetry,
                browser_stream=self.m_browser_stream,
                recorder=self.m_recorder,
                loopback_service=self.m_loopback_service,
                stream_factory=self.m_stream_factory,
                config=AudioEngineConfig(m_input_device_index=self.MIC_INDEX),
            )
            defaults = DefaultDocumentSource(self.m_env_policy, self.m_graph)
            self.m_repo: RefusingSettingsRepository = RefusingSettingsRepository(
                config_dir, defaults
            )
            self.m_state_store: PipelineStateStoreService = PipelineStateStoreService(
                repository=self.m_repo,
                debounce_sec=0.05,
                defaults=defaults,
            )
            assert self.m_state_store.m_initialize().m_is_ok()
            self.m_executor: SwappableCommandExecutor = SwappableCommandExecutor(
                self.m_engine.m_get_command_executor()
            )
            self.m_hydrator: SettingsRuntimeHydrator = SettingsRuntimeHydrator(
                discovery=self.m_discovery,
                graph=self.m_graph,
                pipeline=self.m_pipeline,
                engine=self.m_engine,
                env_policy=self.m_env_policy,
                command_executor=self.m_executor,
            )
            assert self.m_hydrator.m_hydrate_runtime(
                self.m_state_store.m_get_document_snapshot()
            ).m_is_ok()

            self.m_missing_model: str = str(config_dir / "absent" / "silero_vad.onnx")
            self.m_model_gate: threading.Event = threading.Event()  # clear it to hold a download
            self.m_model_gate.set()
            self.m_vad_hook: VadHookBroadcasterService = SpeechGateApiWiring.s_BuildHook(
                self.m_pipeline, self.m_engine
            )
            routing = DeviceRoutingParts(
                self.m_engine, self.m_discovery, self.m_state_store, write_lock
            )
            self.m_write_lock: threading.RLock = routing.m_write_lock
            self.m_output_routing: OutputRoutingService = routing.m_output_routing
            self.m_input_pass: InputReconnectPass = routing.m_input_pass
            self.m_router: ApiRouter = ApiRouter()
            self.m_server: HttpControlServerService = self.__m_wire_server()
            assert self.m_server.m_start().m_is_ok()
            self.m_port: int = self.m_server.m_get_port()
        except Exception:
            raise
        finally:
            pass

    def __m_wire_server(self) -> HttpControlServerService:
        """Register the controllers on the router and return the server over it."""
        try:
            guard = HostOriginGuard.s_Build(self.HOST)
            telemetry_stream = TelemetryStreamService(source=self.m_telemetry)
            recordings = RecordingController(
                recorder=self.m_recorder,
                engine=self.m_engine,
                pipeline=self.m_pipeline,
                discovery=self.m_discovery,
                write_lock=self.m_write_lock,
            )
            controllers = (
                HealthController(
                    self.m_engine,
                    vad_reporter=VadHealthReporter(
                        self.m_pipeline.m_get_voice_activity_sources, self.m_missing_model
                    ),
                ),
                DeviceController(
                    self.m_discovery,
                    loopback_service=self.m_loopback_service,
                    virtual_classifier=self.m_output_routing.m_classify,
                    refresh_guard=self.m_input_pass.m_run_refresh,
                ),
                OutputRoutingController(self.m_output_routing, write_lock=self.m_write_lock),
                EngineControlController(
                    self.m_engine,
                    self.m_pipeline,
                    self.m_recorder,
                    state_store=self.m_state_store,
                    env_policy=self.m_env_policy,
                    write_lock=self.m_write_lock,
                ),
                GlobalSettingsController(
                    GlobalSettingsApplyService(
                        self.m_engine,
                        self.m_discovery,
                        self.m_pipeline,
                        self.m_state_store,
                        SpeakerCaptureSwitch(self.m_engine, self.m_pipeline).m_sync,
                        on_reconfigured=self.m_output_routing.m_apply_saved,
                        write_lock=self.m_write_lock,
                    ),
                    self.m_engine,
                    self.m_state_store,
                    write_lock=self.m_write_lock,
                ),
                TelemetryController(self.m_telemetry, telemetry_stream, guard),
                ModelController(
                    ModelDownloadService(
                        {
                            ModelAssetId.SILERO.value: ModelDownloadSource(
                                self.m_fake_fetch, self.m_missing_model
                            )
                        }
                    )
                ),
                VadHookController(self.m_vad_hook),
                HardwareController(
                    HardwareReportService(HardwareFactReader(), lambda: ()).m_get_report
                ),
                recordings,
            )
            for controller in controllers:
                assert controller.m_register_routes(self.m_router)
            assert GraphApiWiring.s_Register(
                self.m_router,
                self.m_graph,
                self.m_pipeline,
                self.m_engine,
                self.m_state_store,
                self.m_env_policy,
            )
            assert SettingsApiWiring.s_Register(
                self.m_router,
                self.m_state_store,
                self.m_hydrator,
                self.m_graph,
                self.m_env_policy,
                self.m_output_routing.m_apply_saved,
                self.m_write_lock,
            )
            return HttpControlServerService(
                host=self.HOST,
                port=0,
                api_router=self.m_router,
                browser_audio_stream=self.m_browser_stream,
                recording_controller=recordings,
                origin_guard=guard,
                streams=(telemetry_stream, self.m_vad_hook),
            )
        except Exception:
            raise
        finally:
            pass

    def m_fake_fetch(self, dest: Path) -> ServiceResult[str]:
        """Test fetcher: wait for the gate, then write a stand-in model file (no network)."""
        try:
            if not self.m_model_gate.wait(self.MODEL_GATE_TIMEOUT_S):
                return ServiceResult.s_Err("the test did not open m_model_gate in time")
            dest.mkdir(parents=True, exist_ok=True)
            target = dest / "silero_vad.onnx"
            target.write_bytes(b"fake-model")
            return ServiceResult.s_Ok(str(target))
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def m_request_json(
        self,
        method: str,
        path: str,
        body: object = None,
        origin: str | None = None,
    ) -> tuple[int, dict[str, Any]]:
        """Send a request and return its status and answer; text and bytes go out as they are."""
        try:
            raw: bytes | None = None
            if isinstance(body, bytes):
                raw = body
            elif isinstance(body, str):
                raw = body.encode("utf-8")
            elif body is not None:
                raw = json.dumps(body).encode("utf-8")
            headers = {} if raw is None else {"Content-Type": "application/json"}
            if origin is not None:
                headers["Origin"] = origin
            url = f"http://{self.HOST}:{self.m_port}{path}"
            request = urllib.request.Request(url, data=raw, headers=headers, method=method)
            try:
                with urllib.request.urlopen(request, timeout=self.REQUEST_TIMEOUT_S) as resp:
                    return (resp.status, json.loads(resp.read().decode("utf-8")))
            except urllib.error.HTTPError as error:
                return (error.code, json.loads(error.read().decode("utf-8")))
        except Exception:
            raise
        finally:
            pass

    def m_feed(self, samples: np.ndarray) -> bool:
        """Send samples into the open microphone and wait until all of them are processed."""
        try:
            stream = self.m_stream_factory.m_last_stream
            assert stream is not None, "no microphone is open"
            block_size = self.m_engine.m_get_config().m_get_buffer_size_samples()
            target = self.m_engine.m_get_blocks_processed() + samples.shape[0] // block_size
            stream.m_inject_samples(samples)
            deadline = time.monotonic() + self.FEED_TIMEOUT_S
            while self.m_engine.m_get_blocks_processed() < target:
                assert time.monotonic() < deadline, "the engine did not process the samples"
                time.sleep(0.002)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_feed_until(
        self, samples: np.ndarray, is_reached: Callable[[dict[str, Any]], bool]
    ) -> dict[str, Any]:
        """Keep sending samples until the telemetry snapshot shows what is waited for.

        A packet comes only every few milliseconds of real time and only with a block, so the
        newest one can be older than the last blocks that were fed.
        """
        try:
            deadline = time.monotonic() + self.FEED_TIMEOUT_S
            while True:
                self.m_feed(samples)
                code, reply = self.m_request_json("GET", "/api/telemetry/snapshot")
                assert code == 200
                if is_reached(reply["data"]):
                    return reply["data"]
                assert time.monotonic() < deadline, f"never shown: {reply['data']}"
                time.sleep(0.002)
        except Exception:
            raise
        finally:
            pass

    def m_shutdown(self) -> bool:
        """Stop the parts in the order of the app; fail when one of them did not end well."""
        try:
            stopper = PartStopper()
            stopper.m_stop_part("HTTP server", self.m_server.m_stop)
            if self.m_recorder.m_is_recording():
                stopper.m_stop_part("recording", self.m_recorder.m_stop_recording)
            stopper.m_stop_part("engine", self.m_engine.m_stop)
            stopper.m_stop_part("speaker capture", self.m_loopback_service.m_stop)
            stopper.m_stop_part("outputs", self.m_output_routing.m_shutdown)
            self.m_repo.m_is_full = False  # a disk the test filled has room for the last write
            stopper.m_stop_part("settings saving", self.m_state_store.m_shutdown)
            result = stopper.m_get_result()
            assert result.m_is_ok(), result.m_get_message()
            return True
        except Exception:
            raise
        finally:
            pass
