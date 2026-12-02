"""dsp_graph public names and reset_all_nodes behaviour (refactor stage S4.2)."""

import numpy as np

import src.dsp_graph as dsp_graph
from src.dsp_core import AudioNode
from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphEdge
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

    def __init__(self, node_id: str, name: str) -> None:
        super().__init__(node_id=node_id, name=name)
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
        pipe.process_block(np.zeros(GraphApiConstants.BLOCK, dtype=np.float32))
        assert pipe.reset_all_nodes() is True
        assert all(isinstance(n, AudioNode) and n.reset_calls >= 1 for n in nodes)
