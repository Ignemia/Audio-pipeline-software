"""dsp_graph public names and reset_all_nodes behaviour (refactor stage S4.2)."""

import numpy as np

import src.dsp_graph as dsp_graph
from src.dsp_core import AudioNode
from src.dsp_graph import (
    AuditionMode,
    AuditionSelection,
    AudioGraphService,
    AudioPipelineService,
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
            "AudioPipelineService",
        }
    )
    RATE: int = 48000
    BLOCK: int = 128


class ResetSpyNode(PassthroughAudioNode):
    """Passthrough node counting reset calls."""

    def __init__(self, node_id: str, name: str, **kwargs: object) -> None:
        super().__init__(node_id=node_id, name=name, **kwargs)  # type: ignore[arg-type]
        self.reset_calls: int = 0

    def reset(self) -> bool:
        self.reset_calls += 1
        return super().reset()


class TestPublicApi:
    """The package exports exactly the planned names."""

    def test_exports_snapshot(self) -> None:
        assert set(dsp_graph.__all__) == GraphApiConstants.EXPECTED_NAMES
        for name in GraphApiConstants.EXPECTED_NAMES:
            assert hasattr(dsp_graph, name)

    def test_package_info_name(self) -> None:
        assert dsp_graph.DspPackageInfo().get_package_name() == "src.dsp_graph"


class TestResetAllNodes:
    """Pins the surviving reset_all_nodes behaviour."""

    def test_resets_every_graph_node_and_crossfader(self) -> None:
        graph = AudioGraphService()
        nodes: list = [ResetSpyNode("input", "In"), ResetSpyNode("output", "Out")]
        for node in nodes:
            graph.register_node(node)
        graph.replace_edges([GraphEdge("input", "output")])
        pipe = AudioPipelineService(graph_service=graph, sample_rate=GraphApiConstants.RATE, buffer_size=GraphApiConstants.BLOCK)
        pipe.set_audition_selection(AuditionSelection(AuditionMode.RAW_INPUT))
        signal = np.full(GraphApiConstants.BLOCK, 0.5, dtype=np.float32)
        pipe.process_block(signal)
        assert abs(nodes[0].get_telemetry().get_peak_dbfs() - (-6.02)) < 0.1
        assert abs(nodes[1].get_telemetry().get_rms_dbfs() - (-6.02)) < 0.1
        pipe.set_audition_selection(AuditionSelection(AuditionMode.SOLO_NODE, ("output",)))
        pipe.process_block(signal)

        active_shadow = pipe.get_shadow_pool().resolve_shadow_node(nodes[1], is_previous=False)
        prev_shadow = pipe.get_shadow_pool().resolve_shadow_node(nodes[0], is_previous=True)
        pre_active_resets = active_shadow.reset_calls  # type: ignore[attr-defined]
        pre_prev_resets = prev_shadow.reset_calls  # type: ignore[attr-defined]

        assert pipe.reset_all_nodes() is True
        assert all(isinstance(n, AudioNode) and n.reset_calls >= 1 for n in nodes)
        assert active_shadow.reset_calls == pre_active_resets + 1  # type: ignore[attr-defined]
        assert prev_shadow.reset_calls == pre_prev_resets + 1  # type: ignore[attr-defined]
        assert nodes[0].get_telemetry().get_peak_dbfs() == -120.0
        assert nodes[1].get_telemetry().get_rms_dbfs() == -120.0
