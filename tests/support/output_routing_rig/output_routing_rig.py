"""Hardware-free output routing rig: mock engine, VB-Cable discovery, in-memory store."""

import threading
from typing import Any

from src.api import (
    DeviceController,
    GlobalSettingsController,
    OutputRoutingController,
    SettingsController,
    SpeakerCaptureSwitch,
)
from src.app import DefaultPipelineCatalog
from src.app.part_stopper import PartStopper
from src.audio import (
    AudioEngineConfig,
    AudioEngineService,
    BrowserAudioStreamService,
    DeviceDiscoveryService,
    INodeCommandExecutor,
    LoopbackReferenceService,
)
from src.config import (
    GlobalSettingsApplyService,
    InMemorySettingsRepository,
    OutputRoutingService,
    PipelineStateStoreService,
    SettingsApplyService,
    SettingsRuntimeHydrator,
)
from src.dsp_graph import AudioGraphService, AudioPipelineService
from src.visualizer import TelemetryCollectorService
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.mock_loopback_factory import MockLoopbackFactory


class OutputRoutingRig:
    """Hardware-free engine, discovery with a VB-Cable output, in-memory store, launcher wiring."""

    CABLE: str = "CABLE Input (VB-Audio Virtual Cable)"
    PHONES: str = "Sony INZONE H9 Headphones"
    SCARLETT: str = "Scarlett 2i2 Duplex"
    MIC: str = "Legacy Headset Mic"

    def __init__(self, write_lock: Any = None) -> None:
        """Compose the routing controller over mocks; write_lock stands in for the gate."""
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
                    MockAudioBackendProvider.RATES: {48000},
                }
            )
            self.m_discovery: DeviceDiscoveryService = DeviceDiscoveryService(backend=backend)
            self.m_discovery.m_restart_backend_and_scan()
            self.m_factory: MockAudioStreamFactory = MockAudioStreamFactory()
            self.m_graph: AudioGraphService = DefaultPipelineCatalog.s_BuildGraph()
            pipeline = AudioPipelineService(graph_service=self.m_graph)
            self.m_pipeline: AudioPipelineService = pipeline
            self.m_browser_stream: BrowserAudioStreamService = BrowserAudioStreamService(
                chunk_frames=256
            )
            self.m_loopback_service: LoopbackReferenceService = LoopbackReferenceService(
                factory=MockLoopbackFactory()
            )
            self.m_engine: AudioEngineService = AudioEngineService(
                pipeline=pipeline,
                telemetry=TelemetryCollectorService(),
                browser_stream=self.m_browser_stream,
                loopback_service=self.m_loopback_service,
                stream_factory=self.m_factory,
                config=AudioEngineConfig(m_input_device_index=1),
            )
            self.m_store: PipelineStateStoreService = PipelineStateStoreService(
                repository=InMemorySettingsRepository(), debounce_sec=0.01
            )
            self.m_store.m_initialize()
            self.m_lock: threading.RLock = write_lock or threading.RLock()
            self.m_routing: OutputRoutingService = OutputRoutingService(
                engine=self.m_engine,
                discovery=self.m_discovery,
                state_store=self.m_store,
                write_lock=self.m_lock,
            )
            self.m_ctrl: OutputRoutingController = OutputRoutingController(
                self.m_routing, write_lock=self.m_lock
            )
            self.m_hydrator: SettingsRuntimeHydrator = SettingsRuntimeHydrator(
                self.m_discovery, self.m_graph, pipeline, self.m_engine
            )
            self.m_apply: SettingsApplyService = SettingsApplyService(
                self.m_store,
                self.m_hydrator,
                graph=self.m_graph,
                on_hydrated=self.m_routing.m_apply_saved,
                write_lock=self.m_lock,
            )
            self.m_settings: SettingsController = SettingsController(
                self.m_store, self.m_apply, self.m_store.m_flush_now
            )
            self.m_devices: DeviceController = DeviceController(
                self.m_discovery,
                virtual_classifier=self.m_routing.m_classify,
                refresh_guard=self.m_routing.m_run_refresh,
            )
        except Exception:
            raise
        finally:
            pass

    def m_build_engine_ctrl(
        self, executor: INodeCommandExecutor | None = None
    ) -> GlobalSettingsController:
        """Return a global settings controller wired like the launcher does it."""
        try:
            return GlobalSettingsController(
                GlobalSettingsApplyService(
                    self.m_engine,
                    self.m_discovery,
                    self.m_pipeline,
                    self.m_store,
                    SpeakerCaptureSwitch(self.m_engine, self.m_pipeline).m_sync,
                    command_executor=executor,
                    on_reconfigured=self.m_routing.m_apply_saved,
                    write_lock=self.m_lock,
                ),
                self.m_engine,
                self.m_store,
                write_lock=self.m_lock,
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
        """Stop the parts in the order of the app; fail when one of them did not end well."""
        try:
            stopper = PartStopper()
            stopper.m_stop_part("engine", self.m_engine.m_stop)
            stopper.m_stop_part("speaker capture", self.m_loopback_service.m_stop)
            stopper.m_stop_part("outputs", self.m_routing.m_shutdown)
            stopper.m_stop_part("settings saving", self.m_store.m_shutdown)
            result = stopper.m_get_result()
            assert result.m_is_ok(), result.m_get_message()
            return True
        except Exception:
            raise
        finally:
            pass
