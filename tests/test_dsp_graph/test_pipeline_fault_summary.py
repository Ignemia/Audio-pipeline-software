"""Pipeline fault summary test: audio keeps flowing and faulted nodes are summarized."""

import numpy as np
import pytest

from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphEdge
from src.dsp_nodes.passthrough import PassthroughAudioNode
from tests.support.failing_node import FailingNode
from tests.support.fault_test_constants import FaultTestConstants
from tests.test_dsp_core.utils import Dsp_Fault_Tone


class TestPipelineFaultSummary:
    """The pipeline keeps flowing and reports faulted nodes."""

    @pytest.mark.expects_node_faults
    def test_pipeline_block_survives_a_failing_node_and_summarises_it(self) -> None:
        """Verify AudioPipelineService contains failing node and reports fault summary."""
        try:
            graph = AudioGraphService()
            probe = FailingNode()
            graph.m_register_node(PassthroughAudioNode("input", "Mic Input"))
            graph.m_register_node(probe)
            graph.m_register_node(PassthroughAudioNode("output", "Virtual Output"))
            graph.m_replace_edges(
                [GraphEdge("input", FaultTestConstants.PROBE_ID), GraphEdge("comp", "output")]
            )
            pipeline = AudioPipelineService(graph_service=graph)
            block = Dsp_Fault_Tone()
            for _ in range(FaultTestConstants.LIMIT + 2):
                out = pipeline.m_process_block(block)
                np.testing.assert_allclose(out.m_monitor_buffer, block)

            summary = pipeline.m_build_fault_summary()
            assert summary.m_get_total_failures() == FaultTestConstants.LIMIT
            assert summary.m_get_bypassed_ids() == (FaultTestConstants.PROBE_ID,)
            assert summary.m_get_failing_ids() == (FaultTestConstants.PROBE_ID,)
            assert summary.m_get_last_error().startswith("RuntimeError: boom")

            probe.m_broken = False
            assert pipeline.m_update_sample_rate(pipeline.m_sample_rate).m_is_ok()
            pipeline.m_process_block(block)
            cleared = pipeline.m_build_fault_summary()
            assert cleared.m_get_bypassed_ids() == () and cleared.m_get_failing_ids() == ()
            assert cleared.m_get_total_failures() == FaultTestConstants.LIMIT
        except Exception:
            raise
        finally:
            pass
