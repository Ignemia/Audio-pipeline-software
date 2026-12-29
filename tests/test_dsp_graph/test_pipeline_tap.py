"""Tests for the optional audio tap on AudioPipelineService (master chain only)."""

import numpy as np

from src.dsp_graph import (
    AudioGraphService,
    AudioPipelineService,
    AuditionMode,
    AuditionSelection,
    GraphEdge,
)
from tests.support.audition_switcher import AuditionSwitcher
from tests.support.dummy_gain_node import DummyGainNode
from tests.support.recording_audio_tap_sink import RecordingAudioTapSink


class TestPipelineTap:
    """T-4003-09: tap does not change the output; None by default; shadow chains never offer."""

    def __m_pipeline(self) -> AudioPipelineService:
        """Build input -> gain(x2) -> output with a 64-sample buffer."""
        try:
            graph = AudioGraphService()
            graph.m_register_node(DummyGainNode("input", "In", 1.0))
            graph.m_register_node(DummyGainNode("gain", "Gain", 2.0))
            graph.m_register_node(DummyGainNode("output", "Out", 1.0))
            graph.m_replace_edges([GraphEdge("input", "gain"), GraphEdge("gain", "output")])
            return AudioPipelineService(graph_service=graph, sample_rate=48000, buffer_size=64)
        except Exception:
            raise
        finally:
            pass

    def test_tap_does_not_change_output_and_none_is_default(self) -> None:
        """Output is bit-identical with an armed tap; the tap sees raw and every master node."""
        try:
            signal = np.linspace(-0.5, 0.5, 64, dtype=np.float32)
            plain = self.__m_pipeline().m_process_block(signal).m_master_buffer.copy()
            pipe = self.__m_pipeline()
            sink = RecordingAudioTapSink(armed=True)
            assert pipe.m_add_tap_sink(sink)
            tapped = pipe.m_process_block(signal).m_master_buffer
            assert np.array_equal(plain, tapped)
            assert [t for t, _ in sink.m_offers] == ["raw", "input", "gain", "output"]
            assert np.array_equal(sink.m_offers[0][1], signal)
            assert np.array_equal(sink.m_offers[2][1], signal * 2.0)
            assert np.array_equal(sink.m_offers[3][1], plain)
        except Exception:
            raise
        finally:
            pass

    def test_disarmed_tap_receives_nothing_and_can_be_removed(self) -> None:
        """A disarmed sink is never offered audio; m_remove_tap_sink removes it."""
        try:
            pipe = self.__m_pipeline()
            sink = RecordingAudioTapSink(armed=False)
            pipe.m_add_tap_sink(sink)
            pipe.m_process_block(np.zeros(64, dtype=np.float32))
            assert sink.m_offers == []
            sink.m_armed = True
            assert pipe.m_remove_tap_sink(sink)
            pipe.m_process_block(np.zeros(64, dtype=np.float32))
            assert sink.m_offers == []
        except Exception:
            raise
        finally:
            pass

    def test_shadow_audition_chains_never_offer(self) -> None:
        """Soloing a node renders on shadow clones; only the master chain feeds the tap."""
        try:
            pipe = self.__m_pipeline()
            sink = RecordingAudioTapSink(armed=True)
            pipe.m_add_tap_sink(sink)
            AuditionSwitcher.s_Switch(pipe, AuditionSelection(AuditionMode.SOLO_NODE, ("gain",)))
            pipe.m_process_block(np.full(64, 0.25, dtype=np.float32))
            assert [t for t, _ in sink.m_offers] == ["raw", "input", "gain", "output"]
        except Exception:
            raise
        finally:
            pass
