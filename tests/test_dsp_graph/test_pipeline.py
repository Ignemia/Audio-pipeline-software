"""Unit tests for AudioPipelineService 4-mode Click-to-Audition routing."""

import numpy as np

from src.dsp_graph import (
    AudioGraphService,
    AudioPipelineService,
    AuditionMode,
    AuditionSelection,
    GraphEdge,
)
from src.dsp_nodes.passthrough import PassthroughAudioNode
from tests.support.dummy_gain_node import DummyGainNode


class TestAudioPipelineService:
    """Verifies 4-mode auditioning, Master output isolation, and crossfade on mode switch."""

    @staticmethod
    def s_MakePipeline() -> AudioPipelineService:
        """Build 4-node linear test pipeline with deterministic scaling probes."""
        try:
            graph = AudioGraphService()
            graph.m_register_node(PassthroughAudioNode("input", "Mic Input"))
            graph.m_register_node(DummyGainNode("node_a", default_gain=0.5))
            graph.m_register_node(DummyGainNode("node_b", default_gain=0.5))
            graph.m_register_node(PassthroughAudioNode("output", "Virtual Output"))
            graph.m_replace_edges(
                [
                    GraphEdge("input", "node_a"),
                    GraphEdge("node_a", "node_b"),
                    GraphEdge("node_b", "output"),
                ]
            )
            return AudioPipelineService(graph_service=graph, sample_rate=48000, buffer_size=128)
        except Exception:
            raise
        finally:
            pass

    def test_four_audition_modes_and_master_independence(self) -> None:
        """Verify MASTER, RAW_INPUT, SOLO_NODE, and MULTI_SUBCHAIN isolation & crossfade."""
        try:
            pipe = self.s_MakePipeline()
            raw = np.full(128, 0.8, dtype=np.float32)

            out_master = pipe.m_process_block(raw)
            np.testing.assert_allclose(out_master.m_get_master_buffer(), 0.2, atol=1e-5)
            np.testing.assert_allclose(out_master.m_get_monitor_buffer(), 0.2, atol=1e-5)

            sel_raw = AuditionSelection.s_FromNodeIds(["input"])
            assert sel_raw.m_get_mode() == AuditionMode.RAW_INPUT
            pipe.m_set_audition_selection(sel_raw)

            b1 = pipe.m_process_block(raw)
            pipe.m_process_block(raw)
            b3 = pipe.m_process_block(raw)
            np.testing.assert_allclose(b1.m_get_master_buffer(), 0.2, atol=1e-5)
            assert abs(float(b1.m_get_monitor_buffer()[0]) - 0.2) < 1e-4
            assert float(b1.m_get_monitor_buffer()[-1]) > 0.45
            np.testing.assert_allclose(b3.m_get_monitor_buffer(), 0.8, atol=1e-5)

            sel_solo = AuditionSelection.s_FromNodeIds(["node_a"])
            assert sel_solo.m_get_mode() == AuditionMode.SOLO_NODE
            pipe.m_set_audition_selection(sel_solo)
            out_solo = b3
            for _ in range(3):
                out_solo = pipe.m_process_block(raw)
            np.testing.assert_allclose(out_solo.m_get_master_buffer(), 0.2, atol=1e-5)
            np.testing.assert_allclose(out_solo.m_get_monitor_buffer(), 0.4, atol=1e-5)

            sel_multi = AuditionSelection.s_FromNodeIds(["node_b", "node_a"])
            assert sel_multi.m_get_mode() == AuditionMode.MULTI_SUBCHAIN
            pipe.m_set_audition_selection(sel_multi)
            out_multi = out_solo
            for _ in range(3):
                out_multi = pipe.m_process_block(raw)
            np.testing.assert_allclose(out_multi.m_get_monitor_buffer(), 0.2, atol=1e-5)
        except Exception:
            raise
        finally:
            pass

    def test_broken_graph_produces_silence_on_master(self) -> None:
        """Verify incomplete DAG produces silent master output safely."""
        try:
            pipe = self.s_MakePipeline()
            pipe.m_get_graph().m_replace_edges([GraphEdge("input", "node_a")])
            raw = np.full(128, 0.7, dtype=np.float32)
            out = pipe.m_process_block(raw)
            np.testing.assert_array_equal(
                out.m_get_master_buffer(), np.zeros(128, dtype=np.float32)
            )
        except Exception:
            raise
        finally:
            pass
