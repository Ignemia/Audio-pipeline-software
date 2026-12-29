"""Everything that makes sound: devices, node graph, pipeline, engine, recorder and telemetry."""

from pathlib import Path

from src.app.default_pipeline_catalog import DefaultPipelineCatalog
from src.audio import (
    AudioEngineConfig,
    AudioEngineService,
    BrowserAudioStreamService,
    DeviceDiscoveryService,
    DualTrackRecorderService,
    IAudioStreamFactory,
    LoopbackReferenceService,
)
from src.config import RuntimeEnvironmentPolicy
from src.dsp_graph import AudioGraphService, AudioPipelineService
from src.visualizer import TelemetryCollectorService


class SoundParts:
    """Builds the audio services around the default graph; nothing is opened or started."""

    def __init__(
        self,
        env_policy: RuntimeEnvironmentPolicy,
        recordings_dir: Path,
        discovery: DeviceDiscoveryService | None = None,
        stream_factory: IAudioStreamFactory | None = None,
        loopback_service: LoopbackReferenceService | None = None,
    ) -> None:
        """The last three replace the real sound devices in tests."""
        try:
            self.m_discovery: DeviceDiscoveryService = (
                discovery if discovery is not None else DeviceDiscoveryService()
            )
            DefaultPipelineCatalog.s_RegisterCatalog(env_policy)
            self.m_graph: AudioGraphService = DefaultPipelineCatalog.s_BuildGraph(env_policy)
            self.m_pipeline: AudioPipelineService = AudioPipelineService(
                graph_service=self.m_graph
            )
            self.m_telemetry: TelemetryCollectorService = TelemetryCollectorService()
            self.m_browser_stream: BrowserAudioStreamService = BrowserAudioStreamService()
            self.m_recorder: DualTrackRecorderService = DualTrackRecorderService(
                storage_dir=recordings_dir, environment_mode=env_policy.m_get_mode()
            )
            self.m_engine: AudioEngineService = AudioEngineService(
                pipeline=self.m_pipeline,
                telemetry=self.m_telemetry,
                browser_stream=self.m_browser_stream,
                recorder=self.m_recorder,
                stream_factory=stream_factory,
                loopback_service=loopback_service,
                config=AudioEngineConfig(),
            )
        except Exception as exc:
            raise RuntimeError(f"No audio services: {exc}") from exc
        finally:
            pass
