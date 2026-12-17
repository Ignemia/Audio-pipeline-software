"""AudioPipelineService exposes only primary, broadcasting speech sources (T-13003-03)."""

from src.dsp_graph import AudioGraphService, AudioPipelineService
from src.dsp_nodes.speech_gate import SpeechGateNode
from tests.support.reset_spy_node import ResetSpyNode


class TestVoiceActivitySources:
    """Shadow clones and non-source nodes never reach the hook broadcaster."""

    def test_shadow_clones_are_not_sources(self) -> None:
        """Only the primary speech_gate node is returned; a shadow-configured one is skipped."""
        try:
            graph = AudioGraphService()
            primary = SpeechGateNode(node_id="speech_gate")
            shadow = SpeechGateNode(node_id="speech_gate_shadow")
            shadow.m_configure_as_shadow(False)
            for node in (ResetSpyNode("input", "In"), primary, shadow):
                graph.m_register_node(node)
            pipe = AudioPipelineService(graph_service=graph, sample_rate=48000, buffer_size=128)
            sources = pipe.m_get_voice_activity_sources()
            assert sources == [primary]
        except Exception:
            raise
        finally:
            pass
