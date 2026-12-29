"""Failures of the graph and the offline factory are returned, raised or reported."""

from unittest.mock import Mock

import numpy as np
import pytest

from src.dsp_cli import ConfiguredNodeFactory, NodeSettings
from src.dsp_core import AudioNode, DspLog, IReferenceAwareNode, IVoiceActivitySource
from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphEdge
from src.dsp_graph.audio_graph_service import audio_graph_service
from src.dsp_graph.audio_graph_service.utils import Graph_Find_Active_Nodes, Graph_Kahn_Sort
from src.dsp_graph.audio_pipeline_service.utils import Pipeline_Inject_Reference
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from src.dsp_nodes.passthrough import PassthroughAudioNode


class TestGraphFailureResults:
    """No failed compile, apply or audio-path step passes unnoticed."""

    def test_failed_compile_leaves_nodes_and_edges_as_they_were(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Register and remove answer an error and undo their change when compiling fails."""
        try:
            graph = AudioGraphService()
            for node_id in ("input", "output"):
                graph.m_register_node(PassthroughAudioNode(node_id, node_id))
            graph.m_replace_edges([GraphEdge("input", "output")])
            before = graph.m_to_topology_dict()
            monkeypatch.setattr(audio_graph_service, "Graph_Kahn_Sort", Mock(return_value=None))
            assert graph.m_register_node(PassthroughAudioNode("extra", "Extra")).m_is_err()
            assert graph.m_remove_node("output").m_is_err()
            assert graph.m_to_topology_dict() == before
        except Exception:
            raise
        finally:
            pass

    def test_factory_raises_for_settings_the_node_refuses(self) -> None:
        """A node is never handed out with defaults in place of refused settings."""
        try:
            settings = NodeSettings(True, None, {GateParamKeys.THRESH: 999.0})
            factory = ConfiguredNodeFactory(NoiseGateNode, 48000, settings)
            with pytest.raises(RuntimeError, match=GateParamKeys.THRESH):
                factory()
        except Exception:
            raise
        finally:
            pass

    def test_audio_path_failures_reach_the_event_ring(self) -> None:
        """A refused reference and a failed source release push their exception as events."""
        try:
            ring = DspLog.s_GetEventRing()
            ring.m_drain(ring.DEFAULT_CAPACITY)
            refusing = Mock(spec=IReferenceAwareNode)
            refusing.m_set_reference_buffer.side_effect = RuntimeError("reference")
            silence = np.zeros(128, dtype=np.float32)
            assert not Pipeline_Inject_Reference((refusing,), None, False, silence, 128)

            graph = AudioGraphService()
            source = Mock(spec=IVoiceActivitySource)
            source.m_get_node_id = Mock(return_value="voice")
            source.m_release_vad.side_effect = RuntimeError("release")
            pipeline = AudioPipelineService(graph_service=graph, buffer_size=128)
            graph.m_get_all_nodes = Mock(return_value=[source])
            pipeline.m_process_block(silence)

            reported = [str(event[-1]) for event in ring.m_drain(ring.DEFAULT_CAPACITY)]
            assert reported == ["reference", "release"]
        except Exception:
            raise
        finally:
            pass

    def test_broken_edge_is_an_error_not_a_wiring_answer(self) -> None:
        """An exception in the sort or the path search is raised, never "cycle" or "no path"."""
        try:
            ids = ("input", "output")
            nodes: dict[str, AudioNode] = {name: PassthroughAudioNode(name, name) for name in ids}
            broken = Mock()
            broken.m_get_source_id.side_effect = AttributeError("broken edge")
            with pytest.raises(RuntimeError, match="Graph_Kahn_Sort"):
                Graph_Kahn_Sort(nodes, [broken])
            with pytest.raises(RuntimeError, match="Graph_Find_Active_Nodes"):
                Graph_Find_Active_Nodes(nodes, [broken])
            graph = AudioGraphService()
            with pytest.raises(RuntimeError, match="cycle"):
                graph.m_has_cycle([broken])
        except Exception:
            raise
        finally:
            pass
