"""XRT-19: taking a node out or cutting the path fades instead of jumping."""

import numpy as np
import pytest

from src.dsp_core import NodeIds
from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphConstants, GraphEdge
from src.dsp_nodes.passthrough import PassthroughAudioNode
from tests.support.dummy_gain_node import DummyGainNode

RATE = 48000
GAIN = 0.25
FADE_SAMPLES = round(GraphConstants.WIRING_FADE_MS * RATE / 1000)
LARGEST_STEP = 0.02  # a sudden change would be a step of 0.25 or more
NODE = "volume"
AROUND = [GraphEdge(NodeIds.INPUT, NodeIds.OUTPUT)]
THROUGH = [GraphEdge(NodeIds.INPUT, NODE), GraphEdge(NODE, NodeIds.OUTPUT)]


class TestWiringChangeClicks:
    """input -> volume -> output with a constant level, so that every step is the switch."""

    @staticmethod
    def c_Rig(block: int) -> tuple[AudioGraphService, AudioPipelineService]:
        """Return the wired graph and its pipeline."""
        try:
            graph = AudioGraphService()
            for node_id in (NodeIds.INPUT, NodeIds.OUTPUT):
                assert graph.m_register_node(PassthroughAudioNode(node_id, node_id)).m_is_ok()
            assert graph.m_register_node(DummyGainNode(NODE, default_gain=GAIN)).m_is_ok()
            assert graph.m_replace_edges(THROUGH).m_is_ok()
            return graph, AudioPipelineService(graph, RATE, block)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", [64, 128, 1024])
    @pytest.mark.parametrize(
        ("edges", "level"), [(AROUND, 1.0), ([], 0.0)], ids=["node out", "path cut"]
    )
    def test_the_voice_fades_to_the_new_chain(
        self, edges: list[GraphEdge], level: float, block: int
    ) -> None:
        """No step at the change, the new level right after the fade, the microphone untouched."""
        try:
            graph, pipe = self.c_Rig(block)
            voice = np.ones(block, np.float32)
            before = pipe.m_process_block(voice).m_master_buffer.copy()
            assert np.all(before == GAIN)  # the first chain starts without a fade
            assert graph.m_replace_edges(edges).m_is_ok()
            count = FADE_SAMPLES // block + 2
            after = [pipe.m_process_block(voice).m_master_buffer.copy() for _ in range(count)]
            heard = np.concatenate([before, *after])
            assert np.max(np.abs(np.diff(heard))) < LARGEST_STEP
            assert np.all(heard[block + FADE_SAMPLES :] == level)
            assert np.all((heard >= min(GAIN, level)) & (heard <= max(GAIN, level)))
            assert np.all(voice == 1.0)
        except Exception:
            raise
        finally:
            pass

    def test_the_same_wires_again_change_nothing(self) -> None:
        """A new plan with the same nodes in the same order plays on without a fade."""
        try:
            graph, pipe = self.c_Rig(128)
            ramp = np.linspace(0.0, 1.0, 128, dtype=np.float32)
            pipe.m_process_block(ramp)
            assert graph.m_replace_edges(THROUGH).m_is_ok()
            assert np.array_equal(pipe.m_process_block(ramp).m_master_buffer, ramp * GAIN)
        except Exception:
            raise
        finally:
            pass
