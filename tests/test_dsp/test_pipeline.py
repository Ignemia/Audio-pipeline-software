"""Unit tests for AudioPipelineService, 4-mode Click-to-Audition, and 5 ms cosine CrossfadeMixer."""

import numpy as np

from src.dsp_core import AudioNode, NodeImplementationStatus, ServiceResult, StatusCode
from src.dsp_graph import (
    AudioGraphService,
    AudioPipelineService,
    AuditionMode,
    AuditionSelection,
    AuditionShadowPool,
    CrossfadeMixer,
    GraphEdge,
)
from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.visualizer.telemetry import TelemetryCollectorService


class ScalingProbeNode(AudioNode):
    """Deterministic gain scaling node for testing exact audition sub-chain composition."""

    def __init__(self, node_id: str, factor: float) -> None:
        super().__init__(node_id=node_id, name=f"Scale {factor}x")
        self._factor: float = factor

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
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

        # 2. Switch to Raw Input -> monitor crossfades over 240 samples, settles to 0.8; master
        # stays 0.2
        sel_raw = AuditionSelection.from_node_ids(["input"])
        assert sel_raw.get_mode() == AuditionMode.RAW_INPUT
        pipe.set_audition_selection(sel_raw)

        b1 = pipe.process_block(raw)
        pipe.process_block(raw)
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


class StatefulAccumulatorProbeNode(AudioNode):
    """Stateful IIR/accumulator test probe verifying Master vs. Solo isolation and sync."""

    def __init__(self, node_id: str, initial_scale: float = 1.0) -> None:
        super().__init__(
            node_id=node_id,
            name="Stateful Probe",
            implementation_status=NodeImplementationStatus.IMPLEMENTED,
        )
        self._state: float = 0.0
        self._scale: float = initial_scale
        self.m_set_parameter("scale", initial_scale)

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        if (
            param_name == "scale"
            and isinstance(value, (int, float))
            and not isinstance(value, bool)
        ):
            self._scale = float(value)
        return super().m_set_parameter(param_name, value)

    def m_reset(self) -> bool:
        self._state = 0.0
        return super().m_reset()

    def m_create_audition_clone(self) -> AudioNode:
        clone = StatefulAccumulatorProbeNode(self.m_node_id, initial_scale=self._scale)
        clone.m_sync_from(self)
        return clone

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        out = np.empty_like(audio_buffer, dtype=np.float32)
        for idx, sample in enumerate(audio_buffer):
            self._state = 0.9 * self._state + 0.1 * float(sample) * self._scale
            out[idx] = np.float32(self._state)
        self.m_telemetry.m_set_custom_metric("accumulator_state", self._state)
        self.m_telemetry.m_set_custom_metric("scale", self._scale)
        return out


class TestAuditionShadowPoolAndValidation:
    """Verifies stateful Solo isolation, telemetry overlay, and Passthrough validation."""

    def test_stateful_master_is_isolated_during_solo_audition(self) -> None:
        ref_node = StatefulAccumulatorProbeNode("probe", initial_scale=1.0)
        graph = AudioGraphService()
        graph.register_node(PassthroughAudioNode("input", "Mic In"))
        probe = StatefulAccumulatorProbeNode("probe", initial_scale=1.0)
        graph.register_node(probe)
        graph.register_node(PassthroughAudioNode("output", "Out"))
        graph.replace_edges(
            [
                GraphEdge("input", "probe"),
                GraphEdge("probe", "output"),
            ]
        )
        pipe = AudioPipelineService(graph_service=graph, sample_rate=48000, buffer_size=64)

        raw = np.full(64, 0.5, dtype=np.float32)

        # Warm up both in Master mode
        out0 = pipe.process_block(raw)
        ref0 = ref_node.m_process(raw)
        np.testing.assert_allclose(out0.get_master_buffer(), ref0, atol=1e-6)

        # Switch to Solo on stateful probe node -> runs input -> probe; primary advances ONLY once
        pipe.set_audition_selection(AuditionSelection.from_node_ids(["probe"]))
        out1 = pipe.process_block(raw)
        ref1 = ref_node.m_process(raw)
        np.testing.assert_allclose(out1.get_master_buffer(), ref1, atol=1e-6)
        assert [n.m_get_node_id() for n in out1.get_audition_nodes()] == ["input", "probe"]
        assert out1.get_audition_nodes()[-1] is not probe

        # Mutate primary scale -> O(1) _param_version triggers sync_from without resetting primary
        probe.m_set_parameter("scale", 2.0)
        ref_node.m_set_parameter("scale", 2.0)
        out2 = pipe.process_block(raw)
        ref2 = ref_node.m_process(raw)
        np.testing.assert_allclose(out2.get_master_buffer(), ref2, atol=1e-6)
        assert (
            out2.get_audition_nodes()[-1].m_get_telemetry().m_to_dict()["custom_metrics"]["scale"]
            == 2.0
        )

        # Telemetry overlay prefers Solo shadow clone metrics when active
        telem = TelemetryCollectorService(sample_rate=48000, buffer_size=64)
        probe.m_set_parameter("scale", 1.0)
        shadow_probe = pipe.get_shadow_pool().resolve_shadow_node(probe, is_previous=False)
        shadow_probe.m_get_telemetry().m_set_custom_metric("overlay_tag", "solo_shadow")
        telem.collect_cycle(
            input_buffer=raw,
            output_buffer=out2.get_monitor_buffer(),
            total_dsp_ns=1000,
            executed_nodes=(probe,),
            audition_nodes=(shadow_probe,),
            force_emit=True,
        )
        pkt = telem.get_queue().peek_latest()
        assert pkt is not None
        assert (
            pkt.to_dict()["node_metrics"]["probe"]["custom_metrics"]["overlay_tag"] == "solo_shadow"
        )

    def test_passthrough_node_rejects_invalid_gain_values(self) -> None:
        node = PassthroughAudioNode(
            "input",
            "Mic Input",
            implementation_status=NodeImplementationStatus.IMPLEMENTED,
        )
        assert node.m_set_parameter("trim", 6.0).m_is_ok()
        for bad in ("not-a-number", True, float("nan"), float("inf"), 99.0, -99.0):
            res = node.m_set_parameter("trim", bad)
            assert res.m_is_err()
            assert res.m_get_code() == StatusCode.INVALID_PARAMETER
        assert node.m_get_all_parameters()["trim"] == 6.0

    def test_shadow_pool_clear_and_reset(self) -> None:
        pool = AuditionShadowPool()
        node = StatefulAccumulatorProbeNode("p", initial_scale=1.0)
        clone = pool.resolve_shadow_node(node, is_previous=False)
        assert clone is not node
        assert pool.resolve_shadow_node(node, is_previous=False) is clone
        assert pool.reset_all() is True
        assert pool.clear() is True
        assert pool.resolve_shadow_node(node, is_previous=False) is not clone

    def test_input_gain_solo_direct_output_cap_and_selective_multi_order(self) -> None:
        graph = AudioGraphService()
        in_node = PassthroughAudioNode(
            "input",
            "Mic Input",
            implementation_status=NodeImplementationStatus.IMPLEMENTED,
        )
        anc_echo = ScalingProbeNode("anc_filter", 0.5)
        mid_skip = ScalingProbeNode("mid_skip", 0.25)
        out_node = PassthroughAudioNode(
            "output",
            "Virtual Output",
            implementation_status=NodeImplementationStatus.IMPLEMENTED,
        )
        graph.register_node(in_node)
        graph.register_node(anc_echo)
        graph.register_node(mid_skip)
        graph.register_node(out_node)
        graph.replace_edges(
            [
                GraphEdge("input", "anc_filter"),
                GraphEdge("anc_filter", "mid_skip"),
                GraphEdge("mid_skip", "output"),
            ]
        )
        pipe = AudioPipelineService(graph_service=graph, sample_rate=48000, buffer_size=64)
        raw = np.full(64, 0.25, dtype=np.float32)

        # 1. Input open (["input"]): live input gain (-12.04 dB ~= 0.25x -> 0.0625) applies on
        # monitor!
        assert in_node.m_set_parameter("trim", -12.0412).m_is_ok()
        pipe.set_audition_selection(AuditionSelection.from_node_ids(["input"]))
        for _ in range(5):
            out_in = pipe.process_block(raw)
        np.testing.assert_allclose(out_in.get_monitor_buffer(), 0.25 * 0.25, atol=1e-4)

        # Phase inversion on input flips monitor polarity when auditioning input
        assert in_node.m_set_parameter("phaseInvert", True).m_is_ok()
        out_inv = pipe.process_block(raw)
        np.testing.assert_allclose(out_inv.get_monitor_buffer(), -(0.25 * 0.25), atol=1e-4)
        assert in_node.m_set_parameter("phaseInvert", False).m_is_ok()

        # 2. Solo non-output node (e.g. anc_filter): input -> anc_filter directly (skips
        # mid_skip/output)
        assert in_node.m_set_parameter("trim", 6.0206).m_is_ok()  # 2x
        assert out_node.m_set_parameter(
            "gain", -6.0206
        ).m_is_ok()  # 0.5x (should NOT apply in solo anc_filter)
        pipe.set_audition_selection(AuditionSelection.from_node_ids(["anc_filter"]))
        for _ in range(5):
            out_solo_echo = pipe.process_block(raw)
        # 0.25 * 2.0 (input) * 0.5 (anc_filter) = 0.25 (ignores mid_skip 0.25x & output 0.5x)
        np.testing.assert_allclose(out_solo_echo.get_monitor_buffer(), 0.25, atol=1e-4)
        assert [n.m_get_node_id() for n in out_solo_echo.get_audition_nodes()] == [
            "input",
            "anc_filter",
        ]

        # 3. Output open (["output"]): full Master DAG + output gain + outputCap ceiling
        assert in_node.m_set_parameter("trim", 12.0412).m_is_ok()  # 0.25 * 4 = 1.0
        assert out_node.m_set_parameter("gain", 6.0206).m_is_ok()  # boost
        assert out_node.m_set_parameter("outputCap", -12.0412).m_is_ok()  # hard cap at 0.25
        pipe.set_audition_selection(AuditionSelection.from_node_ids(["output"]))
        for _ in range(5):
            out_master = pipe.process_block(raw)
        assert out_master.get_master_buffer().shape == (64,)
        # Uncapped would be 0.25 * 4 * 0.5 * 0.25 * 2 = 0.25; boost gain to +12 dB to prove cap
        # clamps!
        assert out_node.m_set_parameter("gain", 12.0412).m_is_ok()
        out_capped = pipe.process_block(raw)
        np.testing.assert_allclose(out_capped.get_master_buffer(), 0.25, atol=1e-4)

        # 4. Selective multi-node monitor in connection order skipping unselected nodes: ["output",
        # "input"]
        # Normalized in topological order -> ("input", "output"), skipping anc_filter & mid_skip!
        assert in_node.m_set_parameter("trim", 0.0).m_is_ok()
        assert out_node.m_set_parameter("gain", -6.0206).m_is_ok()  # 0.5x
        assert out_node.m_set_parameter("outputCap", 0.0).m_is_ok()
        sel_io = AuditionSelection.from_node_ids(["input", "output"])
        assert sel_io.get_mode() == AuditionMode.MULTI_SUBCHAIN
        pipe.set_audition_selection(sel_io)
        for _ in range(5):
            out_io = pipe.process_block(raw)
        # 0.25 * 1.0 (input) * 0.5 (output) = 0.125 (intermediate anc_filter 0.5 & mid_skip 0.25
        # skipped!)
        np.testing.assert_allclose(out_io.get_monitor_buffer(), 0.125, atol=1e-4)
        assert [n.m_get_node_id() for n in out_io.get_audition_nodes()] == ["input", "output"]

        # 5. Reverse-ordered multi-selection ["mid_skip", "anc_filter"] executes in graph order
        # anc_filter -> mid_skip
        pipe.set_audition_selection(AuditionSelection.from_node_ids(["mid_skip", "anc_filter"]))
        for _ in range(5):
            out_sub = pipe.process_block(raw)
        # 0.25 * 0.5 * 0.25 = 0.03125
        np.testing.assert_allclose(out_sub.get_monitor_buffer(), 0.03125, atol=1e-5)
        assert [n.m_get_node_id() for n in out_sub.get_audition_nodes()] == [
            "anc_filter",
            "mid_skip",
        ]

    def test_passthrough_output_cap_validation_and_alias_cleanup(self) -> None:
        out_node = PassthroughAudioNode(
            "output",
            "Virtual Output",
            implementation_status=NodeImplementationStatus.IMPLEMENTED,
        )
        assert out_node.m_get_all_parameters()["gain"] == 0.0
        assert "trim" not in out_node.m_get_all_parameters()
        assert out_node.m_set_parameter("outputCap", -6.0).m_is_ok()
        assert out_node.m_set_parameter("outputCap", 1.0).m_is_err()
        assert out_node.m_set_parameter("outputCap", -40.0).m_is_err()
        assert out_node.m_set_parameter("phaseInvert", "yes").m_is_err()
        assert out_node.m_clear_parameters() is True
        assert out_node.m_get_all_parameters() == {}

    def test_explicit_multi_mode_single_and_empty_selection(self) -> None:
        graph = AudioGraphService()
        in_node = PassthroughAudioNode(
            "input",
            "Mic Input",
            implementation_status=NodeImplementationStatus.IMPLEMENTED,
        )
        anc_echo = ScalingProbeNode("anc_filter", 0.5)
        out_node = PassthroughAudioNode(
            "output",
            "Virtual Output",
            implementation_status=NodeImplementationStatus.IMPLEMENTED,
        )
        graph.register_node(in_node)
        graph.register_node(anc_echo)
        graph.register_node(out_node)
        graph.replace_edges(
            [
                GraphEdge("input", "anc_filter"),
                GraphEdge("anc_filter", "output"),
            ]
        )
        assert in_node.m_set_parameter("trim", 12.0412).m_is_ok()  # 4x
        assert out_node.m_set_parameter("gain", -6.0206).m_is_ok()  # 0.5x
        assert out_node.m_set_parameter("outputCap", -6.0206).m_is_ok()  # 0.5 ceiling

        pipe = AudioPipelineService(graph_service=graph, sample_rate=48000, buffer_size=64)
        raw = np.full(64, 0.4, dtype=np.float32)

        # Explicit multi with only ["output"] runs ONLY output (skips input 4x and anc_filter 0.5x)
        sel_only_out = AuditionSelection.from_node_ids(
            ["output"], explicit_mode=AuditionMode.MULTI_SUBCHAIN
        )
        assert sel_only_out.get_mode() == AuditionMode.MULTI_SUBCHAIN
        assert sel_only_out.get_selected_ids() == ("output",)
        pipe.set_audition_selection(sel_only_out)
        for _ in range(5):
            blk = pipe.process_block(raw)
        np.testing.assert_allclose(blk.get_monitor_buffer(), 0.2, atol=1e-4)
        assert [n.m_get_node_id() for n in blk.get_audition_nodes()] == ["output"]

        # Explicit multi with single non-I/O node ["anc_filter"] runs ONLY anc_filter (no input
        # prepend)
        sel_only_anc = AuditionSelection.from_node_ids(
            ["anc_filter"], explicit_mode=AuditionMode.MULTI_SUBCHAIN
        )
        assert sel_only_anc.get_mode() == AuditionMode.MULTI_SUBCHAIN
        pipe.set_audition_selection(sel_only_anc)
        for _ in range(5):
            blk = pipe.process_block(raw)
        np.testing.assert_allclose(blk.get_monitor_buffer(), 0.2, atol=1e-4)
        assert [n.m_get_node_id() for n in blk.get_audition_nodes()] == ["anc_filter"]

        # Explicit multi with [] applies zero nodes (raw passthrough) and formats Raw Bypass label
        sel_empty = AuditionSelection.from_node_ids([], explicit_mode=AuditionMode.MULTI_SUBCHAIN)
        assert sel_empty.get_mode() == AuditionMode.MULTI_SUBCHAIN
        assert sel_empty.get_selected_ids() == ()
        assert sel_empty.get_display_label() == "Raw Bypass (No Nodes)"
        pipe.set_audition_selection(sel_empty)
        for _ in range(5):
            blk = pipe.process_block(raw)
        np.testing.assert_allclose(blk.get_monitor_buffer(), 0.4, atol=1e-5)
        assert blk.get_audition_nodes() == ()

        # Default from_node_ids(["output"]) without explicit_mode preserves MASTER_OUTPUT behavior
        assert AuditionSelection.from_node_ids(["output"]).get_mode() == AuditionMode.MASTER_OUTPUT
