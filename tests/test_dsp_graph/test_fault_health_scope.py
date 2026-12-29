"""Fault-health scope: reset closes breakers; disabled nodes and audition clones (M12 review)."""

import numpy as np
import pytest

from src.dsp_core import AudioNode, DspBaseConstants, NodeFaultConstants, NodeRegistry
from src.dsp_graph import (
    AudioGraphService,
    AudioPipelineService,
    AuditionSelection,
    GraphEdge,
    PipelineFaultSummary,
)
from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog
from src.dsp_nodes.passthrough import PassthroughAudioNode
from tests.support.audition_switcher import AuditionSwitcher
from tests.support.failing_node import FailingNode
from tests.support.fault_test_constants import FaultTestConstants
from tests.support.review_fix_constants import ReviewFixConstants
from tests.test_dsp_core.utils import Dsp_Fault_Tone


class TestFaultHealthScope:
    """dsp_health reports exactly the nodes that can degrade the audio the user hears."""

    @staticmethod
    def c_Explode(audio_buffer: np.ndarray) -> np.ndarray:
        """Raise like a broken m_process_core (reports the rejected block size)."""
        try:
            raise RuntimeError(f"{FaultTestConstants.ERROR_TEXT} n={audio_buffer.shape[0]}")
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_CreateNode(node_id: str) -> AudioNode:
        """Create ``node_id`` through a registry populated from the default catalog."""
        try:
            registry = NodeRegistry()
            assert DefaultNodeCatalog.s_RegisterAll(registry).m_is_ok()
            res = registry.m_create(node_id, DspBaseConstants.DEFAULT_SAMPLE_RATE)
            node = res.m_get_data()
            assert res.m_is_ok() and node is not None, res.m_get_message()
            return node
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    @pytest.mark.parametrize("node_id", ReviewFixConstants.RESET_NODE_IDS)
    def test_reset_closes_the_breaker(self, node_id: str, monkeypatch: pytest.MonkeyPatch) -> None:
        """Verify m_reset of the io and AEC nodes closes a tripped circuit breaker."""
        try:
            node = self.c_CreateNode(node_id)
            monkeypatch.setattr(node, "m_process_core", self.c_Explode)
            block = Dsp_Fault_Tone()
            for _ in range(FaultTestConstants.LIMIT):
                node.m_process(block)
            assert node.m_get_fault_state().m_is_tripped()
            assert node.m_reset()
            assert not node.m_get_fault_state().m_is_tripped()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_disabled_node_is_history_not_degradation(self) -> None:
        """Verify a tripped node that is disabled is neither bypassed nor failing."""
        try:
            probe = FailingNode()
            block = Dsp_Fault_Tone()
            for _ in range(FaultTestConstants.LIMIT):
                probe.m_process(block)
            assert PipelineFaultSummary([probe]).m_get_bypassed_ids() == (probe.m_get_node_id(),)
            probe.m_set_enabled(False)
            summary = PipelineFaultSummary([probe])
            assert summary.m_get_bypassed_ids() == () and summary.m_get_failing_ids() == ()
            assert summary.m_get_total_failures() == FaultTestConstants.LIMIT
            entry = summary.m_get_faulted_nodes()[0]
            assert entry[NodeFaultConstants.KEY_ACTIVE] is False
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_audition_clone_faults_are_reported_while_auditioned(self) -> None:
        """Verify a faulting solo clone shows as '<id> (audition)' until audition ends."""
        try:
            graph = AudioGraphService()
            probe = PassthroughAudioNode(ReviewFixConstants.PROBE_ID, FaultTestConstants.PROBE_NAME)
            graph.m_register_node(PassthroughAudioNode("input", "Mic Input"))
            graph.m_register_node(probe)
            graph.m_register_node(PassthroughAudioNode("output", "Virtual Output"))
            graph.m_replace_edges(
                [
                    GraphEdge("input", ReviewFixConstants.PROBE_ID),
                    GraphEdge(ReviewFixConstants.PROBE_ID, "output"),
                ]
            )
            pipeline = AudioPipelineService(graph_service=graph)
            solo = AuditionSelection.s_FromNodeIds([ReviewFixConstants.PROBE_ID])
            assert AuditionSwitcher.s_Switch(pipeline, solo).m_is_ok()
            block = Dsp_Fault_Tone()
            pipeline.m_process_block(block)
            clone = pipeline.m_get_shadow_pool().m_get_current().m_resolve_shadow_node(probe)
            clone.m_process_core = self.c_Explode
            for _ in range(FaultTestConstants.LIMIT):
                pipeline.m_process_block(block)
            summary = pipeline.m_build_fault_summary()
            assert summary.m_get_bypassed_ids() == (ReviewFixConstants.AUDITION_PROBE_ID,)
            assert not probe.m_get_fault_state().m_is_tripped()
            assert summary.m_get_total_failures() == 0

            assert AuditionSwitcher.s_Switch(pipeline, AuditionSelection()).m_is_ok()
            assert pipeline.m_build_fault_summary().m_get_bypassed_ids() == ()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_tripped_node_removed_from_the_chain_stops_degrading_health(self) -> None:
        """Verify a tripped node outside the active chain is history, not degradation."""
        try:
            graph = AudioGraphService()
            probe = FailingNode()
            graph.m_register_node(PassthroughAudioNode("input", "Mic Input"))
            graph.m_register_node(probe)
            graph.m_register_node(PassthroughAudioNode("output", "Virtual Output"))
            graph.m_replace_edges(
                [
                    GraphEdge("input", ReviewFixConstants.PROBE_ID),
                    GraphEdge(ReviewFixConstants.PROBE_ID, "output"),
                ]
            )
            pipeline = AudioPipelineService(graph_service=graph)
            block = Dsp_Fault_Tone()
            for _ in range(FaultTestConstants.LIMIT):
                pipeline.m_process_block(block)
            assert pipeline.m_build_fault_summary().m_get_bypassed_ids() == (
                ReviewFixConstants.PROBE_ID,
            )
            assert graph.m_replace_edges([GraphEdge("input", "output")]).m_is_ok()
            summary = pipeline.m_build_fault_summary()
            assert summary.m_get_bypassed_ids() == () and summary.m_get_failing_ids() == ()
            assert summary.m_get_total_failures() == FaultTestConstants.LIMIT
        except Exception:
            raise
        finally:
            pass
