"""KD-024: a node that returns to the chain or to the solo selection resumes like after a bypass."""

import numpy as np
import pytest

from src.dsp_core import NodeIds
from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphEdge
from src.dsp_graph.audition_selection import AuditionSelection
from src.dsp_nodes.passthrough import PassthroughAudioNode
from tests.support.bypass_probe import BypassProbe
from tests.support.bypass_test_constants import BypassTestConstants as B

LOUD_BLOCKS = 12
SILENT_BLOCKS = 10
PEAK_LIMIT = 1e-3
CROSSFADE_SAMPLES = 300
LEVEL_BLOCKS = 6  # the last blocks of the loud signal, after the node has settled
LEVEL_TOLERANCE = 0.05  # also for the echo canceller, which without a speaker passes the voice


class TestResumeAfterGap:
    """Wired out and back in, and solo off and on, measured on the output after a loud signal."""

    @staticmethod
    def c_Rig(node_id: str) -> tuple[AudioGraphService, AudioPipelineService]:
        """input -> node -> output with the real catalog node."""
        try:
            graph = AudioGraphService()
            for nid in (NodeIds.INPUT, NodeIds.OUTPUT):  # plain pass-through, no tail of their own
                assert graph.m_register_node(PassthroughAudioNode(nid, nid)).m_is_ok()
            assert graph.m_register_node(BypassProbe.s_Node(node_id, {})).m_is_ok()
            edges = [GraphEdge(NodeIds.INPUT, node_id), GraphEdge(node_id, NodeIds.OUTPUT)]
            assert graph.m_replace_edges(edges).m_is_ok()
            return graph, AudioPipelineService(graph_service=graph, sample_rate=B.FS)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Loud(index: int) -> np.ndarray:
        """Loud 40 + 150 Hz block."""
        try:
            t = (np.arange(B.BLOCK) + index * B.BLOCK) / B.FS
            wave = 0.4 * np.sin(2 * np.pi * 40 * t) + 0.4 * np.sin(2 * np.pi * 150 * t)
            return wave.astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_LoudLevel(cls, pipe: AudioPipelineService, buffer_name: str) -> float:
        """Play the loud signal once and return the level its last blocks come out with."""
        try:
            heard = [
                getattr(pipe.m_process_block(cls.c_Loud(i)), buffer_name).copy()
                for i in range(LOUD_BLOCKS)
            ]
            return float(np.sqrt(np.mean(np.concatenate(heard[-LEVEL_BLOCKS:]) ** 2)))
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("node_id", [NodeIds.HPF, NodeIds.LIMITER, NodeIds.AEC])
    def test_wired_out_and_back_in_replays_nothing(self, node_id: str) -> None:
        """The node keeps its filters while unwired; when wired again it starts clean."""
        try:
            graph, pipe = self.c_Rig(node_id)
            around = [GraphEdge(NodeIds.INPUT, NodeIds.OUTPUT)]
            through = [GraphEdge(NodeIds.INPUT, node_id), GraphEdge(node_id, NodeIds.OUTPUT)]
            before = self.c_LoudLevel(pipe, "m_master_buffer")
            assert before > 0.1
            assert graph.m_replace_edges(around).m_is_ok()
            for i in range(LOUD_BLOCKS):
                pipe.m_process_block(self.c_Loud(i))
            silence = np.zeros(B.BLOCK, dtype=np.float32)
            pipe.m_process_block(silence.copy())  # nothing of the bare wire is left to fade out
            assert graph.m_replace_edges(through).m_is_ok()
            peaks = [
                float(np.max(np.abs(pipe.m_process_block(silence.copy()).m_master_buffer)))
                for _ in range(SILENT_BLOCKS)
            ]
            assert max(peaks) < PEAK_LIMIT, peaks
            after = self.c_LoudLevel(pipe, "m_master_buffer")  # silent, but not dead
            assert after == pytest.approx(before, rel=LEVEL_TOLERANCE)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("node_id", [NodeIds.HPF, NodeIds.LIMITER, NodeIds.AEC])
    def test_solo_off_and_on_replays_nothing(self, node_id: str) -> None:
        """A solo clone that sat out some blocks starts clean, also in the crossfade partner."""
        try:
            _, pipe = self.c_Rig(node_id)
            solo = AuditionSelection.s_FromNodeIds([node_id])
            master = AuditionSelection()
            silence = np.zeros(B.BLOCK, dtype=np.float32)
            assert pipe.m_set_audition_selection(solo).m_is_ok()
            before = self.c_LoudLevel(pipe, "m_monitor_buffer")
            assert before > 0.1
            assert pipe.m_set_audition_selection(master).m_is_ok()
            for i in range(LOUD_BLOCKS):
                pipe.m_process_block(self.c_Loud(i))
            assert pipe.m_set_audition_selection(solo).m_is_ok()
            heard = np.concatenate(
                [pipe.m_process_block(silence.copy()).m_monitor_buffer.copy()
                 for _ in range(SILENT_BLOCKS)]
            )
            # the first 5 ms still fade out of the master chain, whose own filter rings on
            assert float(np.max(np.abs(heard[CROSSFADE_SAMPLES:]))) < PEAK_LIMIT
            after = self.c_LoudLevel(pipe, "m_monitor_buffer")
            assert after == pytest.approx(before, rel=LEVEL_TOLERANCE)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("node_id", [NodeIds.HPF, NodeIds.LIMITER, NodeIds.AEC])
    def test_solo_replays_nothing_after_an_audio_restart(self, node_id: str) -> None:
        """No block passes while audio stands still, so the clone has to be cleared at the start."""
        try:
            _, pipe = self.c_Rig(node_id)
            solo = AuditionSelection.s_FromNodeIds([node_id])
            assert pipe.m_set_audition_selection(solo).m_is_ok()
            before = self.c_LoudLevel(pipe, "m_monitor_buffer")
            assert before > 0.1
            assert pipe.m_update_sample_rate(B.FS).m_is_ok()
            silence = np.zeros(B.BLOCK, dtype=np.float32)
            peaks = [
                float(np.max(np.abs(pipe.m_process_block(silence.copy()).m_monitor_buffer)))
                for _ in range(SILENT_BLOCKS)
            ]
            assert max(peaks) < PEAK_LIMIT, peaks
            after = self.c_LoudLevel(pipe, "m_monitor_buffer")
            assert after == pytest.approx(before, rel=LEVEL_TOLERANCE)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("node_id", [NodeIds.HPF, NodeIds.LIMITER, NodeIds.AEC])
    @pytest.mark.parametrize("is_prepared", [True, False])
    def test_leaving_solo_starts_from_the_sound_heard_before(
        self, node_id: str, is_prepared: bool
    ) -> None:
        """The fade begins with the clone the listener hears, not with one that knows no sound."""
        try:
            _, pipe = self.c_Rig(node_id)
            solo = AuditionSelection.s_FromNodeIds([node_id])
            assert pipe.m_set_audition_selection(solo).m_is_ok()
            before = self.c_Loud(0)
            for i in range(LOUD_BLOCKS):
                before = pipe.m_process_block(self.c_Loud(i)).m_monitor_buffer.copy()
            master = AuditionSelection()
            if is_prepared:
                assert pipe.m_switch_audition(master, lambda select: select()).m_is_ok()
            else:
                assert pipe.m_set_audition_selection(master).m_is_ok()
            after = pipe.m_process_block(self.c_Loud(LOUD_BLOCKS)).m_monitor_buffer
            normal_step = float(np.max(np.abs(np.diff(before))))
            assert abs(float(after[0] - before[-1])) < 2.0 * normal_step
        except Exception:
            raise
        finally:
            pass

    def test_nodes_that_stay_in_the_chain_are_not_resumed(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Rewiring around other nodes, and the very first plan, never resume a running node."""
        try:
            graph, pipe = self.c_Rig(NodeIds.HPF)
            calls: list[str] = []
            for node in graph.m_get_all_nodes():
                name = node.m_get_node_id()
                monkeypatch.setattr(node, "m_resume_after_gap", lambda n=name: calls.append(n))
            for i in range(LOUD_BLOCKS):
                pipe.m_process_block(self.c_Loud(i))
            assert graph.m_replace_edges(
                [GraphEdge(NodeIds.INPUT, NodeIds.HPF), GraphEdge(NodeIds.HPF, NodeIds.OUTPUT)]
            ).m_is_ok()
            for i in range(LOUD_BLOCKS):
                pipe.m_process_block(self.c_Loud(i))
            assert calls == []
        except Exception:
            raise
        finally:
            pass
