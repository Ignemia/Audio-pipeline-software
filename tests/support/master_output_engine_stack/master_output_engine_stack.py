"""Engine + mock streams with the master/monitor hardware sinks open (21-002A)."""

import time
from itertools import pairwise
from pathlib import Path

import numpy as np

from src.audio import (
    AudioEngineConfig,
    AudioEngineService,
    BrowserAudioStreamService,
    DualTrackRecorderService,
    LoopbackReferenceService,
    MonitorOutputTarget,
)
from src.dsp_core import AudioNode
from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphEdge
from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.visualizer import TelemetryCollectorService
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.mock_loopback_factory import MockLoopbackFactory


class MasterOutputEngineStack:
    """Hardware-free engine whose master and monitor output sinks are opened on mock devices."""

    RATE: int = 48000
    BLOCK: int = 128

    def __init__(
        self, tmp_path: Path, target: MonitorOutputTarget, filters: tuple[AudioNode, ...] = ()
    ) -> None:
        """Build input -> filters -> output, open both sinks, start the engine."""
        try:
            graph = AudioGraphService()
            chain: list[AudioNode] = [
                PassthroughAudioNode("input", "Mic Input"),
                *filters,
                PassthroughAudioNode("output", "Virtual Output"),
            ]
            for node in chain:
                graph.m_register_node(node)
            graph.m_replace_edges(
                [
                    GraphEdge(source.m_get_node_id(), target_node.m_get_node_id())
                    for source, target_node in pairwise(chain)
                ]
            )
            self.m_pipeline: AudioPipelineService = AudioPipelineService(graph_service=graph)
            self.m_browser: BrowserAudioStreamService = BrowserAudioStreamService(chunk_frames=256)
            self.m_recorder: DualTrackRecorderService = DualTrackRecorderService(
                storage_dir=tmp_path, environment_mode=None
            )
            self.m_factory: MockAudioStreamFactory = MockAudioStreamFactory()
            self.m_telemetry: TelemetryCollectorService = TelemetryCollectorService()
            self.m_engine: AudioEngineService = AudioEngineService(
                pipeline=self.m_pipeline,
                telemetry=self.m_telemetry,
                browser_stream=self.m_browser,
                recorder=self.m_recorder,
                loopback_service=LoopbackReferenceService(factory=MockLoopbackFactory()),
                stream_factory=self.m_factory,
                config=AudioEngineConfig(
                    m_input_device_index=1, m_monitor_enabled=True, m_monitor_target=target
                ),
            )
            bus = self.m_engine.m_get_output_bus()
            bus.m_get_master().m_open(5, "CABLE Input", self.RATE, self.BLOCK)
            bus.m_get_monitor().m_open(6, "Headphones", self.RATE, self.BLOCK)
            assert self.m_engine.m_start().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def m_feed(self, blocks: int, value: float) -> bool:
        """Inject constant mic blocks and wait until the worker processed them."""
        try:
            block = np.full(self.BLOCK, value, dtype=np.float32)
            return all(self.m_feed_block(block) for _ in range(blocks))
        except Exception:
            raise
        finally:
            pass

    def m_feed_block(self, samples: np.ndarray) -> bool:
        """Inject one mono mic block and wait until the worker processed it."""
        try:
            stream = self.m_factory.m_last_stream
            assert stream is not None
            blocks = 1
            before = self.m_engine.m_get_blocks_processed()
            stream.m_inject_samples(samples.reshape(self.BLOCK, 1))
            deadline = time.monotonic() + 2.0
            while (
                self.m_engine.m_get_blocks_processed() < before + blocks
                and time.monotonic() < deadline
            ):
                time.sleep(0.005)
            return self.m_engine.m_get_blocks_processed() >= before + blocks
        except Exception:
            raise
        finally:
            pass

    def m_drain(self, monitor: bool) -> np.ndarray:
        """Run one device callback on the master (or monitor) sink and return its output."""
        try:
            bus = self.m_engine.m_get_output_bus()
            sink = bus.m_get_monitor() if monitor else bus.m_get_master()
            out = np.zeros((self.BLOCK, 2), dtype=np.float32)
            sink.m_audio_callback(out, self.BLOCK, None, None)
            return out
        except Exception:
            raise
        finally:
            pass

    def m_close(self) -> bool:
        """Stop recording, the engine and both sinks."""
        try:
            if self.m_recorder.m_is_recording():
                self.m_recorder.m_stop_recording()
            self.m_engine.m_stop()
            return self.m_engine.m_get_output_bus().m_close_all()
        except Exception:
            raise
        finally:
            pass
