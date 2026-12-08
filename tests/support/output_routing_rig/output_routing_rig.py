"""Hardware-free OutputRoutingController rig: mock engine, VB-Cable discovery, in-memory store."""

from main import DefaultPipelineCatalog
from src.api import BrowserAudioStreamService, OutputRoutingController
from src.audio import AudioEngineConfig, AudioEngineService, DeviceDiscoveryService
from src.config import InMemorySettingsRepository, PipelineStateStoreService
from src.dsp_graph import AudioPipelineService
from src.visualizer import TelemetryCollectorService
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory


class OutputRoutingRig:
    """Hardware-free engine, discovery with a VB-Cable output, and an in-memory store."""

    CABLE: str = "CABLE Input (VB-Audio Virtual Cable)"
    PHONES: str = "Sony INZONE H9 Headphones"
    SCARLETT: str = "Scarlett 2i2 Duplex"

    def __init__(self) -> None:
        """Compose the routing controller over mocks."""
        try:
            backend = MockAudioBackendProvider()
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
            pipeline = AudioPipelineService(
                graph_service=DefaultPipelineCatalog.s_BuildDefaultGraph()
            )
            self.m_engine: AudioEngineService = AudioEngineService(
                pipeline=pipeline,
                telemetry=TelemetryCollectorService(),
                browser_stream=BrowserAudioStreamService(chunk_frames=256),
                stream_factory=self.m_factory,
                config=AudioEngineConfig(input_device_index=1),
            )
            self.m_store: PipelineStateStoreService = PipelineStateStoreService(
                repository=InMemorySettingsRepository(), debounce_sec=0.01
            )
            self.m_store.m_initialize()
            self.m_ctrl: OutputRoutingController = OutputRoutingController(
                engine=self.m_engine, discovery=self.m_discovery, state_store=self.m_store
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
            self.m_store.m_shutdown()
            return True
        except Exception:
            raise
        finally:
            pass
