"""QUALITY-GRAPH-20: the first Solo of a node with a delay starts from the sound heard before."""

import numpy as np
import pytest

from src.dsp_core import AudioNode, NodeIds, ServiceResult
from src.dsp_graph import AudioGraphService, AudioPipelineService, AuditionSelection, GraphEdge
from src.dsp_nodes.denoise import DenoiseNode
from src.dsp_nodes.passthrough import PassthroughAudioNode
from tests.support.bypass_probe import BypassProbe
from tests.support.bypass_test_constants import BypassTestConstants
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory

DELAYED_NODES = (NodeIds.AEC, NodeIds.LIMITER, NodeIds.DENOISE)
PART_S = 0.35  # time between two switches: longer than every delay line and fade
TONE_AMP = 0.3  # below the limiter
SILENT_LEVEL = 1e-3
MAX_SILENT_SAMPLES = 24  # 0.5 ms: a tone and a blend with its delayed copy only cross zero
STEP_FACTOR = 2.0  # of the tone's own largest step


class TestFirstSolo:
    """input -> node -> output with the real catalog node; AI Denoise with a scripted engine."""

    @staticmethod
    def c_Rig(node: AudioNode) -> AudioPipelineService:
        """Return a pipeline around a new node: none of its copies exists yet."""
        try:
            graph = AudioGraphService()
            for end in (NodeIds.INPUT, NodeIds.OUTPUT):
                assert graph.m_register_node(PassthroughAudioNode(end, end)).m_is_ok()
            assert graph.m_register_node(node).m_is_ok()
            node_id = node.m_get_node_id()
            edges = [GraphEdge(NodeIds.INPUT, node_id), GraphEdge(node_id, NodeIds.OUTPUT)]
            assert graph.m_replace_edges(edges).m_is_ok()
            return AudioPipelineService(graph_service=graph, sample_rate=BypassTestConstants.FS)
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Play(
        cls, node_id: str, block: int, selections: tuple[tuple[str, ...], ...], reset_at: int = -1
    ) -> tuple[np.ndarray, np.ndarray]:
        """Play one part of a tone per selection; return the monitor and the sent voice.

        reset_at is the part before which every copy is reset, as a settings load does.
        """
        try:
            factory = FakeDenoiseEngineFactory(FakeDenoiseEngine())
            is_denoise = node_id == NodeIds.DENOISE
            node = DenoiseHarness.s_Make(factory) if is_denoise else BypassProbe.s_Node(node_id, {})
            pipe = cls.c_Rig(node)
            loaded: list[AudioNode] = []

            def switch(wanted: AuditionSelection) -> ServiceResult[bool]:
                """Give a new copy of AI Denoise its own engine, as its loader does; switch."""
                try:
                    for clone in pipe.m_get_shadow_pool().m_get_nodes():
                        if isinstance(clone, DenoiseNode) and clone not in loaded:
                            factory.m_engine = FakeDenoiseEngine()
                            assert clone.m_load_engine().m_is_ok()
                            loaded.append(clone)
                    return pipe.m_set_audition_selection(wanted)
                except Exception:
                    raise
                finally:
                    pass

            part = BypassProbe.s_Blocks(PART_S, block)
            tone = DenoiseHarness.s_Tone(len(selections) * PART_S + 1.0, amp=TONE_AMP)
            heard: list[np.ndarray] = []
            sent: list[np.ndarray] = []
            for index in range(part * len(selections)):
                if index == part * reset_at:
                    assert pipe.m_get_shadow_pool().m_reset_all()
                if index % part == 0:
                    wanted = AuditionSelection.s_FromNodeIds(selections[index // part])
                    switched = pipe.m_switch_audition(wanted, lambda _, new=wanted: switch(new))
                    assert switched.m_is_ok()
                output = pipe.m_process_block(tone[index * block : (index + 1) * block].copy())
                heard.append(output.m_monitor_buffer.copy())
                sent.append(output.m_master_buffer.copy())
            return np.concatenate(heard), np.concatenate(sent)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_LongestSilence(sound: np.ndarray) -> int:
        """Return the length of the longest silent stretch in samples."""
        try:
            loud = np.flatnonzero(np.abs(sound) > SILENT_LEVEL)
            edges = np.concatenate(([-1], loud, [sound.shape[0]]))
            return int(np.max(np.diff(edges))) - 1
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", BypassTestConstants.BLOCKS)
    @pytest.mark.parametrize("node_id", DELAYED_NODES)
    def test_both_new_copies_start_without_a_gap_or_a_step(self, node_id: str, block: int) -> None:
        """Solo, off, bare microphone, Solo: each of the two copies of the node is new once."""
        try:
            solo = (node_id,)
            raw = (NodeIds.INPUT,)
            monitor, _ = self.c_Play(node_id, block, ((), solo, raw, (), solo))
            part = BypassProbe.s_Blocks(PART_S, block) * block
            heard = monitor[part - 1 :]  # with the last sample before the first Solo
            own_step = float(np.max(np.abs(np.diff(DenoiseHarness.s_Tone(0.1, amp=TONE_AMP)))))
            step = float(np.max(np.abs(np.diff(heard))))
            silence = self.c_LongestSilence(heard)
            assert silence <= MAX_SILENT_SAMPLES, f"silent for {silence} samples"
            assert step <= STEP_FACTOR * own_step, f"step {step}, the tone has {own_step}"
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("node_id", DELAYED_NODES)
    def test_the_sent_voice_does_not_notice_the_solo(self, node_id: str) -> None:
        """Bit for bit the voice of a run without Solo, before, at and after each switch."""
        try:
            solo = (node_id,)
            block = BypassTestConstants.BLOCK
            _, alone = self.c_Play(node_id, block, ((), (), (), ()))
            _, sent = self.c_Play(node_id, block, ((), solo, (), solo))
            assert float(np.max(np.abs(sent))) > SILENT_LEVEL
            np.testing.assert_array_equal(sent, alone)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("is_heard", [True, False])
    @pytest.mark.parametrize("node_id", DELAYED_NODES)
    def test_a_reset_copy_plays_no_silence(self, node_id: str, is_heard: bool) -> None:
        """A settings load empties the copies, while they are heard or before the next Solo."""
        try:
            block = BypassTestConstants.BLOCK
            solo = (node_id,)
            selections = ((), solo, solo) if is_heard else ((), solo, (), solo)
            last = len(selections) - 1
            monitor, _ = self.c_Play(node_id, block, selections, reset_at=last)
            part = BypassProbe.s_Blocks(PART_S, block) * block
            silence = self.c_LongestSilence(monitor[last * part :])
            assert silence <= MAX_SILENT_SAMPLES, f"silent for {silence} samples"
        except Exception:
            raise
        finally:
            pass
