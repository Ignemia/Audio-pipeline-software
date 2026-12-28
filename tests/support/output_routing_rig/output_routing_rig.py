"""Hardware-free OutputRoutingController rig: mock engine, VB-Cable discovery, in-memory store."""

import threading

from main import DefaultPipelineCatalog
from src.api import (
    BrowserAudioStreamService,
    DeviceController,
    EngineControlController,
    OutputRoutingController,
    SettingsController,
)
from src.audio import (
    AudioEngineConfig,
    AudioEngineService,
    DeviceDiscoveryService,
    DualTrackRecorderService,
    INodeCommandExecutor,
    LoopbackReferenceService,
)
from src.config import (
    InMemorySettingsRepository,
    PipelineStateStoreService,
    SettingsRuntimeHydrator,
)
from src.dsp_graph import AudioGraphService, AudioPipelineService
from src.visualizer import TelemetryCollectorService
from tests.support.api_mock_loopback_factory import ApiMockLoopbackFactory
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory


class OutputRoutingRig:
    """Hardware-free engine, discovery with a VB-Cable output, in-memory store, launcher wiring."""

    CABLE: str = "CABLE Input (VB-Audio Virtual Cable)"
    PHONES: str = "Sony INZONE H9 Headphones"
    SCARLETT: str = "Scarlett 2i2 Duplex"
    MIC: str = "Legacy Headset Mic"

    def __init__(self) -> None:
        """Compose the routing controller over mocks."""
        try:
            backend = MockAudioBackendProvider()
            self.m_backend: MockAudioBackendProvider = backend
            backend.m_devices.append(
                {
                    "name": OutputRoutingRig.CABLE,
                    "hostapi": 1,
                    "max_input_channels": 0,
                    "max_output_channels": 2,
                    "default_samplerate": 48000.0,
                }
            )
            backend.m_supported_map[len(backend.m_devices) - 1] = {48000}
            self.m_discovery: DeviceDiscoveryService = DeviceDiscoveryService(backend=backend)
            self.m_discovery.m_scan_devices(force_refresh=True)
            self.m_factory: MockAudioStreamFactory = MockAudioStreamFactory()
            self.m_graph: AudioGraphService = DefaultPipelineCatalog.s_BuildDefaultGraph()
            pipeline = AudioPipelineService(graph_service=self.m_graph)
            self.m_pipeline: AudioPipelineService = pipeline
            self.m_browser_stream: BrowserAudioStreamService = BrowserAudioStreamService(
                chunk_frames=256
            )
            self.m_loopback_service: LoopbackReferenceService = LoopbackReferenceService(
                factory=ApiMockLoopbackFactory()
            )
            self.m_engine: AudioEngineService = AudioEngineService(
                pipeline=pipeline,
                telemetry=TelemetryCollectorService(),
                browser_stream=self.m_browser_stream,
                loopback_service=self.m_loopback_service,
                stream_factory=self.m_factory,
                config=AudioEngineConfig(input_device_index=1),
            )
            self.m_store: PipelineStateStoreService = PipelineStateStoreService(
                repository=InMemorySettingsRepository(), debounce_sec=0.01
            )
            self.m_store.m_initialize()
            self.m_lock: threading.RLock = threading.RLock()
            self.m_ctrl: OutputRoutingController = OutputRoutingController(
                engine=self.m_engine,
                discovery=self.m_discovery,
                state_store=self.m_store,
                write_lock=self.m_lock,
            )
            self.m_hydrator: SettingsRuntimeHydrator = SettingsRuntimeHydrator(
                self.m_discovery, self.m_graph, pipeline, self.m_engine
            )
            self.m_settings: SettingsController = SettingsController(
                self.m_store,
                self.m_hydrator,
                graph=self.m_graph,
                on_hydrated=self.m_ctrl.m_apply_saved,
                write_lock=self.m_lock,
            )
            self.m_devices: DeviceController = DeviceController(
                self.m_discovery,
                virtual_classifier=self.m_ctrl.m_classify,
                refresh_guard=self.m_ctrl.m_run_refresh,
            )
        except Exception:
            raise
        finally:
            pass

    def m_build_engine_ctrl(
        self, executor: INodeCommandExecutor | None = None
    ) -> EngineControlController:
        """Return an engine controller wired like the launcher does it."""
        try:
            return EngineControlController(
                self.m_engine,
                self.m_discovery,
                self.m_pipeline,
                DualTrackRecorderService(environment_mode=""),
                self.m_browser_stream,
                state_store=self.m_store,
                command_executor=executor,
                on_reconfigured=self.m_ctrl.m_apply_saved,
            )
        except Exception:
            raise
        finally:
            pass

    def m_put(self, payload: dict[str, object]) -> dict[str, object]:
        """PUT routing and return the data, asserting success."""
        try:
            res = self.m_ctrl.m_put_routing({}, payload)
            data = res.m_get_data()
            assert res.m_is_ok(), res.m_get_message()
            assert data is not None
            return data
        except Exception:
            raise
        finally:
            pass

    def m_close(self) -> bool:
        """Release streams and the store."""
        try:
            self.m_engine.m_output_bus.m_close_all()
            self.m_loopback_service.m_stop()
            self.m_store.m_shutdown()
            return True
        except Exception:
            raise
        finally:
            pass
