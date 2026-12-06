"""Unit tests for MicInputNode and VirtualOutputNode (Milestone 09, Task 9-001)."""

import math

import numpy as np

from src.dsp_core import NodeImplementationStatus, StatusCode
from src.dsp_nodes.io_common import IoNodeTelemetryKeys
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.virtual_output import VirtualOutputNode


class TestIoNodes:
    """Verifies DC removal, digital trim, smoothing, 180 deg phase invert, outputCap, and telemetry.
    """

    def test_mic_input_trim_dc_blocker_phase_invert_and_reset(self) -> None:
        mic = MicInputNode(sample_rate=48000)
        assert mic.m_is_implemented() is True
        assert mic.m_get_implementation_status() == NodeImplementationStatus.IMPLEMENTED

        # Reject invalid types
        assert mic.m_set_parameter("trim", True).m_get_code() == StatusCode.INVALID_PARAMETER
        assert mic.m_set_parameter("trim", 30.0).m_is_err()
        assert mic.m_set_parameter("dcBlock", "on").m_is_err()
        assert mic.m_set_parameter("phaseInvert", 1).m_is_err()
        assert mic.m_set_parameter("gainSmoothMs", -1.0).m_is_err()

        # Verify +6.0206 dB (2x) and 180 deg invert with dcBlock=False
        assert mic.m_set_parameter("dcBlock", False).m_is_ok()
        assert mic.m_set_parameter("trim", 6.0206).m_is_ok()
        x = np.full(128, 0.25, dtype=np.float32)
        y = mic.m_process(x)
        np.testing.assert_allclose(y, 0.5, atol=1e-4)

        assert mic.m_set_parameter("gainSmoothMs", 0.0).m_is_ok()
        assert mic.m_set_parameter("phaseInvert", True).m_is_ok()
        y_inv = mic.m_process(x)
        np.testing.assert_allclose(y_inv, -0.5, atol=1e-4)

        # Verify DC offset removal when dcBlock=True
        mic.m_reset()
        assert mic.m_set_parameter("trim", 0.0).m_is_ok()
        assert mic.m_set_parameter("phaseInvert", False).m_is_ok()
        assert mic.m_set_parameter("dcBlock", True).m_is_ok()
        t = np.arange(128, dtype=np.float32) / 48000.0
        for _ in range(200):
            blk = (0.4 + 0.1 * np.sin(2.0 * math.pi * 1000.0 * t)).astype(np.float32)
            out_dc = mic.m_process(blk)
        assert abs(float(np.mean(out_dc))) < 0.005

        # Bypass returns raw unmodified
        mic.m_set_enabled(False)
        raw_bias = np.full(64, 0.33, dtype=np.float32)
        np.testing.assert_allclose(mic.m_process(raw_bias), raw_bias)

    def test_virtual_output_cap_clip_guard_and_audition_clone_isolation(self) -> None:
        out_node = VirtualOutputNode(sample_rate=48000)
        assert out_node.m_set_parameter("outputCap", -40.0).m_is_err()
        assert out_node.m_set_parameter("gain", 12.0412).m_is_ok()  # 4x
        assert out_node.m_set_parameter("outputCap", -12.0412).m_is_ok()  # 0.25 ceiling

        hot = np.full(128, 0.4, dtype=np.float32)
        processed = out_node.m_process(hot)
        # 0.4 * 4 = 1.6 -> exceeds both 1.0 hardware limit and 0.25 cap
        np.testing.assert_allclose(processed, 0.25, atol=1e-4)
        telem = out_node.m_get_telemetry().m_to_dict()["custom_metrics"]
        assert telem[IoNodeTelemetryKeys.IS_CLIPPING] is True
        assert telem[IoNodeTelemetryKeys.CAP_ENGAGED] is True
        assert out_node.m_get_clipped_samples() == 128

        # Audition clone inherits params cleanly and stays isolated after clear/mutate
        clone = out_node.m_create_audition_clone()
        assert isinstance(clone, VirtualOutputNode)
        assert clone.m_set_parameter("gainSmoothMs", 0.0).m_is_ok()
        assert clone.m_set_parameter("outputCap", 0.0).m_is_ok()
        assert out_node.m_get_parameter("outputCap").m_get_data() == -12.0412

        # NaN/Inf scrubbed safely without poison
        poison = np.array([0.1, float("nan"), float("inf")] + [0.0] * 61, dtype=np.float32)
        safe = out_node.m_process(poison)
        assert np.all(np.isfinite(safe))

    def test_sync_from_preserves_dc_state_and_smooth_gain_ramp(self) -> None:
        primary_in = MicInputNode(sample_rate=48000)
        clone_in = primary_in.m_create_audition_clone()
        assert isinstance(clone_in, MicInputNode)

        t = np.arange(128, dtype=np.float32) / 48000.0
        tone = (0.25 + 0.15 * np.sin(2.0 * math.pi * 300.0 * t)).astype(np.float32)
        for _ in range(20):
            clone_in.m_process(tone)

        dc_before = clone_in.m_get_dc_filter().m_get_dc_estimate()
        assert abs(dc_before) > 0.05

        primary_in.m_set_parameter("trim", 6.0)
        clone_in.m_sync_from(primary_in)
        assert abs(clone_in.m_get_dc_filter().m_get_dc_estimate() - dc_before) < 1e-6

        after = clone_in.m_process(tone)
        # Gain should ramp smoothly upward without snapping back to 1.0 -> DC step jump
        assert abs(float(after[0])) < 0.25
        assert np.all(np.isfinite(after))

        primary_out = VirtualOutputNode(sample_rate=48000)
        clone_out = primary_out.m_create_audition_clone()
        assert isinstance(clone_out, VirtualOutputNode)
        clone_out.m_process((0.2 * np.sin(2.0 * math.pi * 440.0 * t)).astype(np.float32))
        primary_out.m_set_parameter("gain", -6.0)
        clone_out.m_sync_from(primary_out)
        assert clone_out.m_get_gain_stage().m_has_processed_block() is True
        assert clone_out.m_get_gain_stage().m_get_current_linear() > 0.75
