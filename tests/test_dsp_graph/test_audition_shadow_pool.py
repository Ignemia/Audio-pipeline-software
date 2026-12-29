"""Unit tests for AuditionShadowPool, stateful isolation, and Passthrough validation."""

from unittest.mock import Mock

import numpy as np
import pytest

from src.dsp_core import NodeImplementationStatus, ServiceResult, StatusCode
from src.dsp_graph import (
    AudioGraphService,
    AudioPipelineService,
    AuditionMode,
    AuditionSelection,
    AuditionShadowPool,
    GraphEdge,
)
from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.visualizer import TelemetryCollectorService
from tests.support.dummy_gain_node import DummyGainNode
from tests.support.stateful_accumulator_probe_node import StatefulAccumulatorProbeNode


class TestAuditionShadowPoolAndValidation:
    """Verifies stateful Solo isolation, telemetry overlay, and Passthrough validation."""

    def test_stateful_master_is_isolated_during_solo_audition(self) -> None:
        """Verify solo audition advances shadow clone independently from master accumulator."""
        try:
            ref_node = StatefulAccumulatorProbeNode("probe", initial_scale=1.0)
            graph = AudioGraphService()
            graph.m_register_node(PassthroughAudioNode("input", "Mic In"))
            probe = StatefulAccumulatorProbeNode("probe", initial_scale=1.0)
            graph.m_register_node(probe)
            graph.m_register_node(PassthroughAudioNode("output", "Out"))
            graph.m_replace_edges(
                [
                    GraphEdge("input", "probe"),
                    GraphEdge("probe", "output"),
                ]
            )
            pipe = AudioPipelineService(graph_service=graph, sample_rate=48000, buffer_size=64)

            raw = np.full(64, 0.5, dtype=np.float32)

            out0 = pipe.m_process_block(raw)
            ref0 = ref_node.m_process(raw)
            np.testing.assert_allclose(out0.m_get_master_buffer(), ref0, atol=1e-6)

            pipe.m_set_audition_selection(AuditionSelection.s_FromNodeIds(["probe"]))
            out1 = pipe.m_process_block(raw)
            ref1 = ref_node.m_process(raw)
            np.testing.assert_allclose(out1.m_get_master_buffer(), ref1, atol=1e-6)
            assert [n.m_get_node_id() for n in out1.m_get_audition_nodes()] == ["input", "probe"]
            assert out1.m_get_audition_nodes()[-1] is not probe

            probe.m_set_parameter("scale", 2.0)
            ref_node.m_set_parameter("scale", 2.0)
            out2 = pipe.m_process_block(raw)
            ref2 = ref_node.m_process(raw)
            np.testing.assert_allclose(out2.m_get_master_buffer(), ref2, atol=1e-6)
            assert (
                out2.m_get_audition_nodes()[-1].m_get_telemetry().m_to_dict()["custom_metrics"][
                    "scale"
                ]
                == 2.0
            )

            telem = TelemetryCollectorService(
                sample_rate=48000, buffer_size=64, emit_interval_ms=0.0
            )
            probe.m_set_parameter("scale", 1.0)
            shadow_probe = pipe.m_get_shadow_pool().m_resolve_shadow_node(
                probe, is_previous=False
            )
            shadow_probe.m_get_telemetry().m_set_custom_metric("overlay_tag", "solo_shadow")
            telem.m_collect_cycle(
                input_buffer=raw,
                output_buffer=out2.m_get_monitor_buffer(),
                total_dsp_ns=1000,
                executed_nodes=(probe,),
                audition_nodes=(shadow_probe,),
            )
            pkt = telem.m_get_latest().m_get_data()
            assert pkt is not None
            assert (
                pkt.m_to_dict()["node_metrics"]["probe"]["custom_metrics"]["overlay_tag"]
                == "solo_shadow"
            )
        except Exception:
            raise
        finally:
            pass

    def test_passthrough_node_rejects_invalid_gain_values(self) -> None:
        """Verify Passthrough node rejects bool, NaN, Inf, string, and out-of-range trims."""
        try:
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
        except Exception:
            raise
        finally:
            pass

    def test_shadow_pool_clear_and_reset(self) -> None:
        """Verify AuditionShadowPool caching, reset, and clear lifecycle."""
        try:
            pool = AuditionShadowPool()
            node = StatefulAccumulatorProbeNode("p", initial_scale=1.0)
            clone = pool.m_resolve_shadow_node(node, is_previous=False)
            assert clone is not node
            assert pool.m_resolve_shadow_node(node, is_previous=False) is clone
            block = np.full(64, 0.5, dtype=np.float32)
            fresh_output = node.m_create_audition_clone().m_process(block)
            clone.m_process(block)
            assert not np.array_equal(clone.m_process(block), fresh_output)  # it has state
            assert pool.m_reset_all() is True
            np.testing.assert_array_equal(clone.m_process(block), fresh_output)
            assert pool.m_clear() is True
            assert pool.m_resolve_shadow_node(node, is_previous=False) is not clone
        except Exception:
            raise
        finally:
            pass

    def test_input_gain_solo_direct_output_cap_and_selective_multi_order(self) -> None:
        """Verify solo input, solo node, full master output cap, and multi-subchain ordering."""
        try:
            graph = AudioGraphService()
            in_node = PassthroughAudioNode(
                "input",
                "Mic Input",
                implementation_status=NodeImplementationStatus.IMPLEMENTED,
            )
            anc_echo = DummyGainNode("anc_filter", default_gain=0.5)
            mid_skip = DummyGainNode("mid_skip", default_gain=0.25)
            out_node = PassthroughAudioNode(
                "output",
                "Virtual Output",
                implementation_status=NodeImplementationStatus.IMPLEMENTED,
            )
            graph.m_register_node(in_node)
            graph.m_register_node(anc_echo)
            graph.m_register_node(mid_skip)
            graph.m_register_node(out_node)
            graph.m_replace_edges(
                [
                    GraphEdge("input", "anc_filter"),
                    GraphEdge("anc_filter", "mid_skip"),
                    GraphEdge("mid_skip", "output"),
                ]
            )
            pipe = AudioPipelineService(graph_service=graph, sample_rate=48000, buffer_size=64)
            raw = np.full(64, 0.25, dtype=np.float32)

            assert in_node.m_set_parameter("trim", -12.0412).m_is_ok()
            pipe.m_set_audition_selection(AuditionSelection.s_FromNodeIds(["input"]))
            out_in = pipe.m_process_block(raw)
            for _ in range(4):
                out_in = pipe.m_process_block(raw)
            np.testing.assert_allclose(out_in.m_get_monitor_buffer(), 0.25 * 0.25, atol=1e-4)

            assert in_node.m_set_parameter("phaseInvert", True).m_is_ok()
            out_inv = pipe.m_process_block(raw)
            np.testing.assert_allclose(out_inv.m_get_monitor_buffer(), -(0.25 * 0.25), atol=1e-4)
            assert in_node.m_set_parameter("phaseInvert", False).m_is_ok()

            assert in_node.m_set_parameter("trim", 6.0206).m_is_ok()
            assert out_node.m_set_parameter("gain", -6.0206).m_is_ok()
            pipe.m_set_audition_selection(AuditionSelection.s_FromNodeIds(["anc_filter"]))
            out_solo_echo = pipe.m_process_block(raw)
            for _ in range(4):
                out_solo_echo = pipe.m_process_block(raw)
            np.testing.assert_allclose(out_solo_echo.m_get_monitor_buffer(), 0.25, atol=1e-4)
            assert [n.m_get_node_id() for n in out_solo_echo.m_get_audition_nodes()] == [
                "input",
                "anc_filter",
            ]

            assert in_node.m_set_parameter("trim", 12.0412).m_is_ok()
            assert out_node.m_set_parameter("gain", 6.0206).m_is_ok()
            assert out_node.m_set_parameter("outputCap", -12.0412).m_is_ok()
            pipe.m_set_audition_selection(AuditionSelection.s_FromNodeIds(["output"]))
            out_master = pipe.m_process_block(raw)
            for _ in range(4):
                out_master = pipe.m_process_block(raw)
            assert out_master.m_get_master_buffer().shape == (64,)
            assert out_node.m_set_parameter("gain", 12.0412).m_is_ok()
            out_capped = pipe.m_process_block(raw)
            np.testing.assert_allclose(out_capped.m_get_master_buffer(), 0.25, atol=1e-4)

            assert in_node.m_set_parameter("trim", 0.0).m_is_ok()
            assert out_node.m_set_parameter("gain", -6.0206).m_is_ok()
            assert out_node.m_set_parameter("outputCap", 0.0).m_is_ok()
            sel_io = AuditionSelection.s_FromNodeIds(["input", "output"])
            assert sel_io.m_get_mode() == AuditionMode.MULTI_SUBCHAIN
            pipe.m_set_audition_selection(sel_io)
            out_io = pipe.m_process_block(raw)
            for _ in range(4):
                out_io = pipe.m_process_block(raw)
            np.testing.assert_allclose(out_io.m_get_monitor_buffer(), 0.125, atol=1e-4)
            assert [n.m_get_node_id() for n in out_io.m_get_audition_nodes()] == [
                "input",
                "output",
            ]

            pipe.m_set_audition_selection(
                AuditionSelection.s_FromNodeIds(["mid_skip", "anc_filter"])
            )
            out_sub = pipe.m_process_block(raw)
            for _ in range(4):
                out_sub = pipe.m_process_block(raw)
            np.testing.assert_allclose(out_sub.m_get_monitor_buffer(), 0.03125, atol=1e-5)
            assert [n.m_get_node_id() for n in out_sub.m_get_audition_nodes()] == [
                "anc_filter",
                "mid_skip",
            ]
        except Exception:
            raise
        finally:
            pass

    def test_passthrough_output_cap_validation_and_alias_cleanup(self) -> None:
        """Verify outputCap parameter bounds and parameter clear behavior."""
        try:
            out_node = PassthroughAudioNode(
                "output",
                "Virtual Output",
                implementation_status=NodeImplementationStatus.IMPLEMENTED,
            )
            assert out_node.m_get_all_parameters()["trim"] == 0.0
            for alias, other, value in (("gain", "trim", -6.0), ("trim", "gain", 3.0)):
                assert out_node.m_set_parameter(alias, value).m_is_ok()
                assert out_node.m_get_all_parameters()[alias] == value
                assert other not in out_node.m_get_all_parameters()
            assert out_node.m_set_parameter("outputCap", -6.0).m_is_ok()
            assert out_node.m_set_parameter("outputCap", 1.0).m_is_err()
            assert out_node.m_set_parameter("outputCap", -40.0).m_is_err()
            assert out_node.m_set_parameter("phaseInvert", "yes").m_is_err()
            assert out_node.m_clear_parameters() is True
            assert out_node.m_get_all_parameters() == {}
        except Exception:
            raise
        finally:
            pass

    def test_explicit_multi_mode_single_and_empty_selection(self) -> None:
        """Verify explicit MULTI_SUBCHAIN runs exact selected nodes including empty raw bypass."""
        try:
            graph = AudioGraphService()
            in_node = PassthroughAudioNode(
                "input",
                "Mic Input",
                implementation_status=NodeImplementationStatus.IMPLEMENTED,
            )
            anc_echo = DummyGainNode("anc_filter", default_gain=0.5)
            out_node = PassthroughAudioNode(
                "output",
                "Virtual Output",
                implementation_status=NodeImplementationStatus.IMPLEMENTED,
            )
            graph.m_register_node(in_node)
            graph.m_register_node(anc_echo)
            graph.m_register_node(out_node)
            graph.m_replace_edges(
                [
                    GraphEdge("input", "anc_filter"),
                    GraphEdge("anc_filter", "output"),
                ]
            )
            assert in_node.m_set_parameter("trim", 12.0412).m_is_ok()
            assert out_node.m_set_parameter("gain", -6.0206).m_is_ok()
            assert out_node.m_set_parameter("outputCap", -6.0206).m_is_ok()

            pipe = AudioPipelineService(graph_service=graph, sample_rate=48000, buffer_size=64)
            raw = np.full(64, 0.4, dtype=np.float32)

            sel_only_out = AuditionSelection.s_FromNodeIds(
                ["output"], explicit_mode=AuditionMode.MULTI_SUBCHAIN
            )
            assert sel_only_out.m_get_mode() == AuditionMode.MULTI_SUBCHAIN
            assert sel_only_out.m_get_selected_ids() == ("output",)
            pipe.m_set_audition_selection(sel_only_out)
            blk = pipe.m_process_block(raw)
            for _ in range(4):
                blk = pipe.m_process_block(raw)
            np.testing.assert_allclose(blk.m_get_monitor_buffer(), 0.2, atol=1e-4)
            assert [n.m_get_node_id() for n in blk.m_get_audition_nodes()] == ["output"]

            sel_only_anc = AuditionSelection.s_FromNodeIds(
                ["anc_filter"], explicit_mode=AuditionMode.MULTI_SUBCHAIN
            )
            assert sel_only_anc.m_get_mode() == AuditionMode.MULTI_SUBCHAIN
            pipe.m_set_audition_selection(sel_only_anc)
            for _ in range(5):
                blk = pipe.m_process_block(raw)
            np.testing.assert_allclose(blk.m_get_monitor_buffer(), 0.2, atol=1e-4)
            assert [n.m_get_node_id() for n in blk.m_get_audition_nodes()] == ["anc_filter"]

            sel_empty = AuditionSelection.s_FromNodeIds(
                [], explicit_mode=AuditionMode.MULTI_SUBCHAIN
            )
            assert sel_empty.m_get_mode() == AuditionMode.MULTI_SUBCHAIN
            assert sel_empty.m_get_selected_ids() == ()
            assert sel_empty.m_get_display_label() == "Raw Bypass (No Nodes)"
            pipe.m_set_audition_selection(sel_empty)
            for _ in range(5):
                blk = pipe.m_process_block(raw)
            np.testing.assert_allclose(blk.m_get_monitor_buffer(), 0.4, atol=1e-5)
            assert blk.m_get_audition_nodes() == ()

            assert (
                AuditionSelection.s_FromNodeIds(["output"]).m_get_mode()
                == AuditionMode.MASTER_OUTPUT
            )
        except Exception:
            raise
        finally:
            pass

    def test_a_refused_copy_is_tried_again(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The clone stays out of date; the control thread repeats the copy, the DSP thread not."""
        try:
            pool = AuditionShadowPool()
            primary = DummyGainNode()
            clone = pool.m_resolve_shadow_node(primary)
            old_version = clone.m_get_param_version()
            primary.m_set_parameter("gain", 3.0)
            refusal = Mock(return_value=ServiceResult.s_Err("refused"))
            with monkeypatch.context() as patch:
                patch.setattr(clone, "m_set_parameter", refusal)
                for _ in range(3):
                    assert pool.m_resolve_shadow_node(primary) is clone
            assert refusal.call_count == 1
            assert clone.m_get_param_version() == old_version
            assert clone.m_get_parameter("gain").m_get_data() == 2.0
            assert pool.m_prepare_clones((primary,), (), False)
            assert clone.m_get_parameter("gain").m_get_data() == 3.0
            assert clone.m_get_param_version() == primary.m_get_param_version()
        except Exception:
            raise
        finally:
            pass
