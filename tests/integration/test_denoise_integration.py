"""Integration: AI Denoise in the default chain, resting while the speech gate is closed."""

import numpy as np
import pytest

from src.app import DefaultPipelineCatalog
from src.config import DefaultSettingsFactory, RuntimeEnvironmentMode, RuntimeEnvironmentPolicy
from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphEdge
from src.dsp_nodes.denoise import DenoiseNode
from src.dsp_nodes.speech_gate import FailPolicy, SpeechGateNode
from tests.integration.integration_constants import IntegrationConstants
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_test_constants import SpeechGateTestConstants

pytestmark = pytest.mark.integration


class TestDenoiseIntegration:
    """The default workstation chain with a scripted detector and a model-free engine."""

    SPEECH_S: float = 1.5
    SILENCE_S: float = 2.0
    RESUME_S: float = 1.5
    SETTLE_S: float = 1.0

    @staticmethod
    def c_Script() -> np.ndarray:
        """Return speech, silence and speech again as one probability per detector hop."""
        try:
            hop = SpeechGateTestConstants.HOP_SILERO
            hops_per_second = SpeechGateTestConstants.MODEL_RATE / hop
            parts = (
                (TestDenoiseIntegration.SPEECH_S, 1.0),
                (TestDenoiseIntegration.SILENCE_S, 0.0),
                (TestDenoiseIntegration.RESUME_S, 1.0),
            )
            return np.concatenate(
                [np.full(round(length * hops_per_second), value) for length, value in parts]
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Pipeline(engine: FakeDenoiseEngine) -> tuple[AudioPipelineService, AudioGraphService]:
        """Build the default chain around a scripted speech gate and a loaded denoise node."""
        try:
            built = DefaultPipelineCatalog.s_BuildGraph(
                RuntimeEnvironmentPolicy(mode=RuntimeEnvironmentMode.FULL_WORKSTATION)
            )
            gate = SpeechGateNode(
                runner=ScriptedVadRunner(
                    TestDenoiseIntegration.c_Script(), SpeechGateTestConstants.HOP_SILERO
                )
            )
            applied = gate.m_apply_parameter_batch(
                {SpeechGateTestConstants.KEY_FAIL_POLICY: FailPolicy.FAIL_CLOSED.value}
            )
            assert applied.m_is_ok(), applied.m_get_message()
            denoise = DenoiseHarness.s_Make(FakeDenoiseEngineFactory(engine))
            swapped = {node.m_get_node_id(): node for node in (gate, denoise)}
            graph = AudioGraphService()
            for node in built.m_get_all_nodes():
                assert graph.m_register_node(swapped.get(node.m_get_node_id(), node)).m_is_ok()
            edges = [GraphEdge(*pair) for pair in DefaultSettingsFactory.DEFAULT_EDGE_CHAIN]
            assert graph.m_replace_edges(edges).m_is_ok()
            pipeline = AudioPipelineService(
                graph_service=graph,
                sample_rate=IntegrationConstants.RATE,
                buffer_size=IntegrationConstants.BLOCK,
            )
            return pipeline, graph
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Run(
        pipeline: AudioPipelineService, seconds: float, start_sample: int
    ) -> tuple[np.ndarray, int]:
        """Feed a tone for seconds; return the master output and the next sample position."""
        try:
            block = IntegrationConstants.BLOCK
            count = round(seconds * IntegrationConstants.RATE / block)
            position = start_sample
            out = np.zeros(count * block, np.float32)
            silence = np.zeros(block, np.float32)
            for index in range(count):
                time_s = np.arange(position, position + block) / IntegrationConstants.RATE
                mic = (0.3 * np.sin(2.0 * np.pi * 220.0 * time_s)).astype(np.float32)
                result = pipeline.m_process_block(mic, silence, False)
                out[index * block : (index + 1) * block] = result.m_get_master_buffer()
                position += block
            return out, position
        except Exception:
            raise
        finally:
            pass

    def test_denoise_rests_while_the_speech_gate_is_closed(self) -> None:
        """The gate state reaches AI Denoise: it sleeps in the pause and wakes with the voice."""
        try:
            engine = FakeDenoiseEngine()
            pipeline, graph = self.c_Pipeline(engine)
            denoise = graph.m_get_node("denoise").m_get_data()
            assert isinstance(denoise, DenoiseNode)
            _, position = self.c_Run(pipeline, self.SPEECH_S, 0)
            status = denoise.m_publish_denoise_status()
            assert status.m_speech_gate_first is True and status.m_asleep is False
            assert engine.m_hops > 0
            _, position = self.c_Run(pipeline, self.SETTLE_S, position)
            assert denoise.m_publish_denoise_status().m_asleep is True
            hops_asleep = engine.m_hops
            quiet, position = self.c_Run(pipeline, self.SILENCE_S - self.SETTLE_S - 0.1, position)
            assert engine.m_hops == hops_asleep
            assert np.max(np.abs(quiet)) < 1e-4
            voice, _ = self.c_Run(pipeline, self.RESUME_S, position)
            assert denoise.m_publish_denoise_status().m_asleep is False
            assert engine.m_hops > hops_asleep
            assert np.isfinite(voice).all() and np.max(np.abs(voice)) > 0.01
        except Exception:
            raise
        finally:
            pass

    def test_denoise_keeps_working_when_the_speech_gate_is_bypassed(self) -> None:
        """A switched-off speech gate neither silences nor puts AI Denoise to sleep."""
        try:
            engine = FakeDenoiseEngine()
            pipeline, graph = self.c_Pipeline(engine)
            gate = graph.m_get_node("speech_gate").m_get_data()
            denoise = graph.m_get_node("denoise").m_get_data()
            assert gate is not None and isinstance(denoise, DenoiseNode)
            assert gate.m_set_enabled(False)
            _, position = self.c_Run(pipeline, self.SPEECH_S + self.SETTLE_S, 0)
            hops = engine.m_hops
            self.c_Run(pipeline, self.SETTLE_S, position)
            assert denoise.m_publish_denoise_status().m_asleep is False
            assert engine.m_hops > hops
        except Exception:
            raise
        finally:
            pass
