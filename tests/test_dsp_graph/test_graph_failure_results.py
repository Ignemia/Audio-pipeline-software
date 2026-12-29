"""Failures of the graph and the offline factory are returned, raised or reported."""

from unittest.mock import Mock, PropertyMock

import numpy as np
import pytest

from src.dsp_cli import ConfiguredNodeFactory, NodeSettings
from src.dsp_core import AudioNode, DspLog, IReferenceAwareNode, IVoiceActivitySource
from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphEdge
from src.dsp_graph.chain_executor import ChainExecutor
from src.dsp_graph.execution_plan_compiler import ExecutionPlanCompiler
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from src.dsp_nodes.passthrough import PassthroughAudioNode


class TestGraphFailureResults:
    """No failed compile, apply or audio-path step passes unnoticed."""

    def test_failed_compile_leaves_nodes_and_edges_as_they_were(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Registering answers an error and undoes its change when compiling fails."""
        try:
            graph = AudioGraphService()
            for node_id in ("input", "output"):
                graph.m_register_node(PassthroughAudioNode(node_id, node_id))
            graph.m_replace_edges([GraphEdge("input", "output")])
            before = (graph.m_get_plan_with_edges(), graph.m_get_all_nodes())
            monkeypatch.setattr(ExecutionPlanCompiler, "s_Sort", Mock(return_value=None))
            assert graph.m_register_node(PassthroughAudioNode("extra", "Extra")).m_is_err()
            assert (graph.m_get_plan_with_edges(), graph.m_get_all_nodes()) == before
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
            assert not ChainExecutor.s_BindReference((refusing,), silence, False)

            graph = AudioGraphService()
            source = Mock(spec=IVoiceActivitySource)
            source.m_get_node_id = Mock(return_value="voice")
            source.m_release_vad.side_effect = RuntimeError("release")
            pipeline = AudioPipelineService(graph_service=graph, buffer_size=128)
            assert graph.m_register_node(source).m_is_ok()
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
            type(broken).m_source_id = PropertyMock(side_effect=ValueError("broken edge"))
            with pytest.raises(RuntimeError, match="s_Sort"):
                ExecutionPlanCompiler.s_Sort(nodes, [broken])
            with pytest.raises(RuntimeError, match="s_FindActiveNodes"):
                ExecutionPlanCompiler.s_FindActiveNodes(nodes, [broken])
            graph = AudioGraphService()
            with pytest.raises(RuntimeError, match="cycle"):
                graph.m_has_cycle([broken])
        except Exception:
            raise
        finally:
            pass
