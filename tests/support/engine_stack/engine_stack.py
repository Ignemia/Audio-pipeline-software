"""AudioEngineService test stack wired to ProbeNode and MockAudioStreamFactory."""

import threading
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pytest

from src.audio import (
    AudioEngineConfig,
    AudioEngineConstants,
    AudioEngineService,
    BrowserAudioStreamService,
    DualTrackRecorderService,
    LoopbackReferenceService,
)
from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphEdge
from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.visualizer import TelemetryCollectorService
from tests.support.engine_command_test_constants import EngineCommandTestConstants
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.mock_loopback_factory import MockLoopbackFactory
from tests.support.mock_managed_stream import MockManagedStream
from tests.support.probe_node import ProbeNode
from tests.support.tone_generator import ToneGenerator


class EngineStack:
    """Engine wired to a probe-node graph and an in-memory stream."""

    def __init__(self, tmp_path: Path) -> None:
        """Construct graph, probe node, mock stream factory, and engine."""
        try:
            graph = AudioGraphService()
            self.m_probe: ProbeNode = ProbeNode()
            graph.m_register_node(PassthroughAudioNode("input", "Mic Input"))
            graph.m_register_node(self.m_probe)
            graph.m_register_node(PassthroughAudioNode("output", "Virtual Output"))
            graph.m_replace_edges(
                [
                    GraphEdge("input", EngineCommandTestConstants.PROBE_ID),
                    GraphEdge(EngineCommandTestConstants.PROBE_ID, "output"),
                ]
            )
            self.m_factory: MockAudioStreamFactory = MockAudioStreamFactory()
            self.m_browser: BrowserAudioStreamService = BrowserAudioStreamService(chunk_frames=256)
            self.m_engine: AudioEngineService = AudioEngineService(
                pipeline=AudioPipelineService(graph_service=graph),
                telemetry=TelemetryCollectorService(),
                browser_stream=self.m_browser,
                recorder=DualTrackRecorderService(storage_dir=tmp_path, environment_mode=None),
                loopback_service=LoopbackReferenceService(factory=MockLoopbackFactory()),
                stream_factory=self.m_factory,
                config=AudioEngineConfig(m_input_device_index=1),
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_StartGated(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, gate: threading.Event
    ) -> "EngineStack":
        """Start an engine whose worker is held inside its first block by ``gate``."""
        try:
            monkeypatch.setattr(
                AudioEngineConstants,
                "STOP_JOIN_TIMEOUT_S",
                EngineCommandTestConstants.SHORT_JOIN_S,
            )
            stack = EngineStack(tmp_path)
            stack.m_probe.m_gate = gate
            assert stack.m_engine.m_start().m_is_ok()
            stack.m_stream().m_inject_samples(stack.m_block(0))
            assert stack.m_probe.m_entered.wait(EngineCommandTestConstants.WAIT_S)
            return stack
        except Exception:
            raise
        finally:
            pass

    def m_stream(self) -> MockManagedStream:
        """Return opened MockManagedStream instance."""
        try:
            stream = self.m_factory.m_last_stream
            assert stream is not None
            return stream
        except Exception:
            raise
        finally:
            pass

    def m_block(self, index: int) -> np.ndarray:
        """Synthesize deterministic mono sine block for block index ``index``."""
        try:
            tone = ToneGenerator.s_Sine(
                EngineCommandTestConstants.TONE_HZ,
                EngineCommandTestConstants.BLOCK,
                EngineCommandTestConstants.SAMPLE_RATE,
                EngineCommandTestConstants.TONE_AMP,
                first=index * EngineCommandTestConstants.BLOCK,
            )
            return tone.astype(np.float32).reshape(-1, 1)
        except Exception:
            raise
        finally:
            pass

    def m_wait_until(self, predicate: Callable[[], bool]) -> bool:
        """Poll ``predicate`` until True or WAIT_S timeout expires."""
        try:
            deadline = time.monotonic() + EngineCommandTestConstants.WAIT_S
            while time.monotonic() < deadline:
                if predicate():
                    return True
                time.sleep(EngineCommandTestConstants.POLL_S)
            return predicate()
        except Exception:
            raise
        finally:
            pass
