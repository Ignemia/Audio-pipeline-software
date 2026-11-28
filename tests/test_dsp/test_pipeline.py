"""Unit tests for AudioPipelineService, 4-mode Click-to-Audition, and 5 ms cosine CrossfadeMixer."""

import numpy as np

from src.dsp.base import AudioNode
from src.dsp.graph import AudioGraphService, GraphEdge
from src.dsp.pipeline import (
    AuditionMode,
    AuditionSelection,
    AudioPipelineService,
    CrossfadeMixer,
    PassthroughAudioNode,
)


class ScalingProbeNode(AudioNode):
    """Deterministic gain scaling node for testing exact audition sub-chain composition."""

    def __init__(self, node_id: str, factor: float) -> None:
        super().__init__(node_id=node_id, name=f"Scale {factor}x")
        self._factor: float = factor

    def _process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        return (audio_buffer * self._factor).astype(np.float32)


class TestCrossfadeMixer:
    """Verifies exact 240-sample raised-cosine fade across multiple 128-sample blocks."""

    def test_raised_cosine_multi_block_continuity_zero_click(self) -> None:
        mixer = CrossfadeMixer(sample_rate=48000, crossfade_ms=5.0)
        assert mixer.get_fade_length() == 240
        assert mixer.is_transitioning() is False

        prev_sig = np.full(128, -0.5, dtype=np.float32)
        next_sig = np.full(128, +0.5, dtype=np.float32)
        out1 = np.zeros(128, dtype=np.float32)
        out2 = np.zeros(128, dtype=np.float32)
        out3 = np.zeros(128, dtype=np.float32)

        assert mixer.trigger_transition() is True
        assert mixer.blend(prev_sig, next_sig, out1) is True
        assert mixer.is_transitioning() is True  # 128 / 240 completed
        assert mixer.blend(prev_sig, next_sig, out2) is True
        assert mixer.is_transitioning() is False  # 240 / 240 completed mid-block 2
        assert mixer.blend(prev_sig, next_sig, out3) is False

        combined = np.concatenate((out1, out2, out3))
        # Starts cleanly at -0.5, ends cleanly at +0.5, strictly monotonic, tiny step derivative
        assert abs(float(combined[0]) - (-0.5)) < 1e-5
        assert abs(float(combined[239]) - 0.5) < 1e-5
        assert abs(float(combined[240]) - 0.5) < 1e-5
        diffs = np.diff(combined)
        assert np.all(diffs >= -1e-6)
        assert float(np.max(diffs)) < 0.01  # No step click!


class TestAudioPipelineService:
    """Verifies 4-mode auditioning, Master output isolation, and crossfade on mode switch."""

    @staticmethod
    def _make_pipeline() -> AudioPipelineService:
        graph = AudioGraphService()
        graph.register_node(PassthroughAudioNode("input", "Mic Input"))
        graph.register_node(ScalingProbeNode("node_a", 0.5))
        graph.register_node(ScalingProbeNode("node_b", 0.5))
        graph.register_node(PassthroughAudioNode("output", "Virtual Output"))
        graph.replace_edges(
            [
                GraphEdge("input", "node_a"),
                GraphEdge("node_a", "node_b"),
                GraphEdge("node_b", "output"),
            ]
        )
        return AudioPipelineService(graph_service=graph, sample_rate=48000, buffer_size=128)

    def test_four_audition_modes_and_master_independence(self) -> None:
        pipe = self._make_pipeline()
        raw = np.full(128, 0.8, dtype=np.float32)

        # 1. Master Output -> 0.8 * 0.5 * 0.5 = 0.2
        out_master = pipe.process_block(raw)
        np.testing.assert_allclose(out_master.get_master_buffer(), 0.2, atol=1e-5)
        np.testing.assert_allclose(out_master.get_monitor_buffer(), 0.2, atol=1e-5)

        # 2. Switch to Raw Input -> monitor crossfades over 240 samples, settles to 0.8; master stays 0.2
        sel_raw = AuditionSelection.from_node_ids(["input"])
        assert sel_raw.get_mode() == AuditionMode.RAW_INPUT
        pipe.set_audition_selection(sel_raw)

        b1 = pipe.process_block(raw)
        b2 = pipe.process_block(raw)
        b3 = pipe.process_block(raw)
        np.testing.assert_allclose(b1.get_master_buffer(), 0.2, atol=1e-5)
        # First sample begins near previous target (0.2); block 3 settled at 0.8
        assert abs(float(b1.get_monitor_buffer()[0]) - 0.2) < 1e-4
        assert float(b1.get_monitor_buffer()[-1]) > 0.45
        np.testing.assert_allclose(b3.get_monitor_buffer(), 0.8, atol=1e-5)

        # 3. Solo single node_a -> settles at 0.4 while master remains 0.2
        sel_solo = AuditionSelection.from_node_ids(["node_a"])
        assert sel_solo.get_mode() == AuditionMode.SOLO_NODE
        pipe.set_audition_selection(sel_solo)
        for _ in range(3):
            out_solo = pipe.process_block(raw)
        np.testing.assert_allclose(out_solo.get_master_buffer(), 0.2, atol=1e-5)
        np.testing.assert_allclose(out_solo.get_monitor_buffer(), 0.4, atol=1e-5)

        # 4. Multi-node subchain [node_b, node_a] -> executed in topological order -> 0.2
        sel_multi = AuditionSelection.from_node_ids(["node_b", "node_a"])
        assert sel_multi.get_mode() == AuditionMode.MULTI_SUBCHAIN
        pipe.set_audition_selection(sel_multi)
        for _ in range(3):
            out_multi = pipe.process_block(raw)
        np.testing.assert_allclose(out_multi.get_monitor_buffer(), 0.2, atol=1e-5)

    def test_broken_graph_produces_silence_on_master(self) -> None:
        pipe = self._make_pipeline()
        pipe.get_graph().replace_edges([GraphEdge("input", "node_a")])
        raw = np.full(128, 0.7, dtype=np.float32)
        out = pipe.process_block(raw)
        np.testing.assert_array_equal(out.get_master_buffer(), np.zeros(128, dtype=np.float32))
