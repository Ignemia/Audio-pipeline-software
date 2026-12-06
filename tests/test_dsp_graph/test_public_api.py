"""dsp_graph public names and reset_all_nodes behaviour (refactor stage S4.2)."""

from typing import Any

import numpy as np

import src.dsp_graph as dsp_graph
from src.dsp_graph import (
    AudioGraphService,
    AudioPipelineService,
    AuditionMode,
    AuditionSelection,
    GraphEdge,
)
from src.dsp_nodes.passthrough import PassthroughAudioNode


class GraphApiConstants:
    """Expected exports and geometry."""

    EXPECTED_NAMES: frozenset = frozenset(
        {
            "DspPackageInfo",
            "InputPortRole",
            "GraphConstants",
            "GraphJsonKeys",
            "GraphEdge",
            "CompiledExecutionPlan",
            "AudioGraphService",
            "AuditionMode",
            "AuditionConstants",
            "AuditionSelection",
            "CrossfadeMixer",
            "ShadowSlot",
            "AuditionShadowPool",
            "PipelineBlockOutput",
            "PipelineFaultSummary",
            "AudioPipelineService",
        }
    )
    RATE: int = 48000
    BLOCK: int = 128


class ResetSpyNode(PassthroughAudioNode):
    """Passthrough node counting reset calls."""

    def __init__(self, node_id: str, name: str, **kwargs: Any) -> None:
        super().__init__(node_id=node_id, name=name, **kwargs)
        self.reset_calls: int = 0

    def m_reset(self) -> bool:
        self.reset_calls += 1
        return super().m_reset()


class TestPublicApi:
    """The package exports exactly the planned names."""

    def test_exports_snapshot(self) -> None:
        assert set(dsp_graph.__all__) == GraphApiConstants.EXPECTED_NAMES
        for name in GraphApiConstants.EXPECTED_NAMES:
            assert hasattr(dsp_graph, name)

    def test_package_info_name(self) -> None:
        assert dsp_graph.DspPackageInfo().m_get_package_name() == "src.dsp_graph"


class TestResetAllNodes:
    """Pins the surviving reset_all_nodes behaviour."""

    def test_resets_every_graph_node_and_crossfader(self) -> None:
        graph = AudioGraphService()
        nodes: list[ResetSpyNode] = [ResetSpyNode("input", "In"), ResetSpyNode("output", "Out")]
        for node in nodes:
            graph.m_register_node(node)
        graph.m_replace_edges([GraphEdge("input", "output")])
        pipe = AudioPipelineService(
            graph_service=graph,
            sample_rate=GraphApiConstants.RATE,
            buffer_size=GraphApiConstants.BLOCK,
        )
        pipe.m_set_audition_selection(AuditionSelection(AuditionMode.RAW_INPUT))
        signal = np.full(GraphApiConstants.BLOCK, 0.5, dtype=np.float32)
        pipe.m_process_block(signal)
        assert abs(nodes[0].m_get_telemetry().m_get_peak_dbfs() - (-6.02)) < 0.1
        assert abs(nodes[1].m_get_telemetry().m_get_rms_dbfs() - (-6.02)) < 0.1
        pipe.m_set_audition_selection(AuditionSelection(AuditionMode.SOLO_NODE, ("output",)))
        pipe.m_process_block(signal)

        active_shadow = pipe.m_get_shadow_pool().m_resolve_shadow_node(nodes[1], is_previous=False)
        prev_shadow = pipe.m_get_shadow_pool().m_resolve_shadow_node(nodes[0], is_previous=True)
        assert isinstance(active_shadow, ResetSpyNode)
        assert isinstance(prev_shadow, ResetSpyNode)
        pre_active_resets = active_shadow.reset_calls
        pre_prev_resets = prev_shadow.reset_calls

        assert pipe.m_reset_all_nodes() is True
        assert all(isinstance(n, ResetSpyNode) and n.reset_calls >= 1 for n in nodes)
        assert active_shadow.reset_calls == pre_active_resets + 1
        assert prev_shadow.reset_calls == pre_prev_resets + 1
        assert nodes[0].m_get_telemetry().m_get_peak_dbfs() == -120.0
        assert nodes[1].m_get_telemetry().m_get_rms_dbfs() == -120.0
