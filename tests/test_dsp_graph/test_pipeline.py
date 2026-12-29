"""Unit tests for AudioPipelineService 4-mode Click-to-Audition routing."""

from typing import cast

import numpy as np
import pytest

from src.dsp_core import AudioNode, DspLog, ServiceResult, StatusCode
from src.dsp_graph import (
    AudioGraphService,
    AudioPipelineService,
    AuditionConstants,
    AuditionMode,
    AuditionSelection,
    GraphEdge,
)
from src.dsp_nodes.passthrough import PassthroughAudioNode
from tests.support.audition_switcher import AuditionSwitcher
from tests.support.counting_lock import CountingLock
from tests.support.dummy_gain_node import DummyGainNode
from tests.support.recording_dsp_log_sink import RecordingDspLogSink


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
        """Verify MASTER, MIC_INPUT, SOLO_NODE, and MULTI_SUBCHAIN isolation & crossfade."""
        try:
            pipe = self.s_MakePipeline()
            raw = np.full(128, 0.8, dtype=np.float32)

            out_master = pipe.m_process_block(raw)
            np.testing.assert_allclose(out_master.m_master_buffer, 0.2, atol=1e-5)
            np.testing.assert_allclose(out_master.m_monitor_buffer, 0.2, atol=1e-5)

            sel_raw = AuditionSelection.s_FromNodeIds(["input"])
            assert sel_raw.m_mode == AuditionMode.MIC_INPUT
            AuditionSwitcher.s_Switch(pipe, sel_raw)

            b1 = pipe.m_process_block(raw)
            first_monitor = b1.m_monitor_buffer.copy()  # good until the next block
            pipe.m_process_block(raw)
            b3 = pipe.m_process_block(raw)
            np.testing.assert_allclose(b1.m_master_buffer, 0.2, atol=1e-5)
            assert abs(float(first_monitor[0]) - 0.2) < 1e-4
            assert float(first_monitor[-1]) > 0.45
            np.testing.assert_allclose(b3.m_monitor_buffer, 0.8, atol=1e-5)

            sel_solo = AuditionSelection.s_FromNodeIds(["node_a"])
            assert sel_solo.m_mode == AuditionMode.SOLO_NODE
            AuditionSwitcher.s_Switch(pipe, sel_solo)
            out_solo = b3
            for _ in range(3):
                out_solo = pipe.m_process_block(raw)
            np.testing.assert_allclose(out_solo.m_master_buffer, 0.2, atol=1e-5)
            np.testing.assert_allclose(out_solo.m_monitor_buffer, 0.4, atol=1e-5)

            sel_multi = AuditionSelection.s_FromNodeIds(["node_b", "node_a"])
            assert sel_multi.m_mode == AuditionMode.MULTI_SUBCHAIN
            AuditionSwitcher.s_Switch(pipe, sel_multi)
            out_multi = out_solo
            for _ in range(3):
                out_multi = pipe.m_process_block(raw)
            np.testing.assert_allclose(out_multi.m_monitor_buffer, 0.2, atol=1e-5)
        except Exception:
            raise
        finally:
            pass

    def test_broken_graph_produces_silence_on_master(self) -> None:
        """Verify incomplete DAG produces silent master output safely."""
        try:
            pipe = self.s_MakePipeline()
            graph = pipe.m_get_graph()
            assert isinstance(graph, AudioGraphService)
            graph.m_replace_edges([GraphEdge("input", "node_a")])
            raw = np.full(128, 0.7, dtype=np.float32)
            out = pipe.m_process_block(raw)
            np.testing.assert_array_equal(
                out.m_master_buffer, np.zeros(128, dtype=np.float32)
            )
        except Exception:
            raise
        finally:
            pass

    def test_refused_selection_and_sample_rate_change_nothing(self) -> None:
        """No selection and an impossible rate are errors; the pipeline goes on as before."""
        try:
            pipe = self.s_MakePipeline()
            selected = AuditionSelection.s_FromNodeIds(["node_a"])
            assert AuditionSwitcher.s_Switch(pipe, selected).m_is_ok()
            missing = AuditionSwitcher.s_Switch(pipe, cast(AuditionSelection, None))
            for refused in (missing, pipe.m_update_sample_rate(0)):
                assert refused.m_is_err()
                assert refused.m_get_code() == StatusCode.INVALID_PARAMETER
            assert pipe.m_get_audition_selection() == selected
            assert pipe.m_sample_rate == 48000
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("node_ids", "level"), [(["input"], 0.8), (["node_a"], 0.4), (["node_a", "loose"], 0.2)]
    )
    def test_no_block_takes_the_lock_of_the_graph(
        self, node_ids: list[str], level: float, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Web requests hold it while they copy every setting; listening never waits for them."""
        try:
            pipe = self.s_MakePipeline()
            graph = pipe.m_get_graph()
            assert isinstance(graph, AudioGraphService)
            assert graph.m_register_node(DummyGainNode("loose", default_gain=0.5)).m_is_ok()
            lock = CountingLock()
            monkeypatch.setattr(graph, "_AudioGraphService__m_lock", lock)
            AuditionSwitcher.s_Switch(pipe, AuditionSelection.s_FromNodeIds(node_ids))
            raw = np.full(128, 0.8, dtype=np.float32)
            for _ in range(4):
                block = pipe.m_process_block(raw)
            np.testing.assert_allclose(block.m_monitor_buffer, level, atol=1e-5)
            assert lock.m_acquired == 0
        except Exception:
            raise
        finally:
            pass

    def test_a_node_that_refuses_the_rate_is_named(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The other nodes still get the rate; the answer and the log name the one that did not."""
        sink = RecordingDspLogSink()
        DspLog.s_InstallSink(sink)
        try:
            pipe = self.s_MakePipeline()
            nodes = {node.m_get_node_id(): node for node in pipe.m_get_graph().m_get_all_nodes()}
            refusal = ServiceResult.s_Err("too fast", data=False)
            monkeypatch.setattr(nodes["node_a"], "m_set_sample_rate", lambda _rate: refusal)
            answer = pipe.m_update_sample_rate(44100)
            assert answer.m_is_err() and "node_a" in answer.m_get_message()
            assert nodes["node_b"].m_get_sample_rate() == 44100
            assert [entry[1] for entry in sink.m_entries] == ["node_a"]
            assert sink.m_payloads[0][1] == {"reason": "too fast"}
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)

    def test_a_clone_that_does_not_reset_is_reported(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A clone that keeps old sound makes the rate change an error."""
        try:
            pipe = self.s_MakePipeline()
            AuditionSwitcher.s_Switch(pipe, AuditionSelection.s_FromNodeIds(["node_a"]))
            clone = pipe.m_process_block(np.zeros(128, np.float32)).m_audition_nodes[-1]
            monkeypatch.setattr(clone, "m_reset", lambda: False)
            assert pipe.m_update_sample_rate(48000).m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_crossfade_blocks_reuse_one_monitor_buffer(self) -> None:
        """The fade writes into a work buffer: no new array for each block on the DSP thread."""
        try:
            pipe = self.s_MakePipeline()
            selected = AuditionSelection.s_FromNodeIds(["node_a"])
            assert AuditionSwitcher.s_Switch(pipe, selected).m_is_ok()
            raw = np.full(128, 0.8, dtype=np.float32)
            first = pipe.m_process_block(raw).m_monitor_buffer
            second = pipe.m_process_block(raw).m_monitor_buffer  # 5 ms: still fading
            assert np.shares_memory(first, second)
        except Exception:
            raise
        finally:
            pass

    def test_raw_input_listening_without_an_input_node_plays_the_capture(self) -> None:
        """With no input node there is nothing to apply: the monitor gets the captured sound."""
        try:
            graph = AudioGraphService()
            graph.m_register_node(DummyGainNode("node_a", default_gain=0.5))
            pipe = AudioPipelineService(graph_service=graph, sample_rate=48000, buffer_size=128)
            raw = np.full(128, 0.8, dtype=np.float32)
            selected = AuditionSelection.s_FromNodeIds(["input"])
            assert selected.m_mode == AuditionMode.MIC_INPUT
            assert AuditionSwitcher.s_Switch(pipe, selected).m_is_ok()
            for _ in range(3):
                block = pipe.m_process_block(raw)
            np.testing.assert_allclose(block.m_monitor_buffer, raw, atol=1e-6)
        except Exception:
            raise
        finally:
            pass

    def test_a_preview_copy_that_fails_falls_back_to_the_master_sound(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The master chain is untouched and the monitor plays it, without any bad sample."""
        try:
            graph = AudioGraphService()
            broken = DummyGainNode("node_a", default_gain=0.5)
            attempts: list[int] = []

            def refuse() -> AudioNode:
                """A copy that cannot be made."""
                try:
                    attempts.append(1)
                    raise RuntimeError("no copy")
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(broken, "m_create_audition_clone", refuse)
            graph.m_register_node(PassthroughAudioNode("input", "Mic Input"))
            graph.m_register_node(PassthroughAudioNode("output", "Virtual Output"))
            graph.m_replace_edges([GraphEdge("input", "output")])
            pipe = AudioPipelineService(graph_service=graph, sample_rate=48000, buffer_size=128)
            selected = AuditionSelection.s_FromNodeIds(["node_a"])
            assert AuditionSwitcher.s_Switch(pipe, selected).m_is_ok()
            # A switch would refuse the broken node; one that joins later is copied in a block.
            graph.m_register_node(broken)
            graph.m_replace_edges([GraphEdge("input", "node_a"), GraphEdge("node_a", "output")])
            raw = np.full(128, 0.8, dtype=np.float32)
            ring = DspLog.s_GetEventRing()
            ring.m_drain(ring.DEFAULT_CAPACITY)
            for _ in range(3):
                block = pipe.m_process_block(raw)
                np.testing.assert_allclose(block.m_master_buffer, 0.4, atol=1e-6)
                np.testing.assert_allclose(block.m_monitor_buffer, 0.4, atol=1e-6)
                assert block.m_audition_label == AuditionConstants.LABEL_MASTER
            assert len(attempts) == 1  # not in every block
            assert len(ring.m_drain(ring.DEFAULT_CAPACITY)) == 1

            monkeypatch.undo()
            assert broken.m_set_parameter("gain", 0.5).m_is_ok()  # a change allows a new attempt
            for _ in range(4):
                block = pipe.m_process_block(raw)
            assert block.m_audition_label == selected.m_get_display_label()
        except Exception:
            raise
        finally:
            pass
