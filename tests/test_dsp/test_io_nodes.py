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
        assert mic.is_implemented() is True
        assert mic.get_implementation_status() == NodeImplementationStatus.IMPLEMENTED

        # Reject invalid types
        assert mic.set_parameter("trim", True).get_code() == StatusCode.INVALID_PARAMETER
        assert mic.set_parameter("trim", 30.0).is_err()
        assert mic.set_parameter("dcBlock", "on").is_err()
        assert mic.set_parameter("phaseInvert", 1).is_err()
        assert mic.set_parameter("gainSmoothMs", -1.0).is_err()

        # Verify +6.0206 dB (2x) and 180 deg invert with dcBlock=False
        assert mic.set_parameter("dcBlock", False).is_ok()
        assert mic.set_parameter("trim", 6.0206).is_ok()
        x = np.full(128, 0.25, dtype=np.float32)
        y = mic.process(x)
        np.testing.assert_allclose(y, 0.5, atol=1e-4)

        assert mic.set_parameter("gainSmoothMs", 0.0).is_ok()
        assert mic.set_parameter("phaseInvert", True).is_ok()
        y_inv = mic.process(x)
        np.testing.assert_allclose(y_inv, -0.5, atol=1e-4)

        # Verify DC offset removal when dcBlock=True
        mic.reset()
        assert mic.set_parameter("trim", 0.0).is_ok()
        assert mic.set_parameter("phaseInvert", False).is_ok()
        assert mic.set_parameter("dcBlock", True).is_ok()
        t = np.arange(128, dtype=np.float32) / 48000.0
        for _ in range(200):
            blk = (0.4 + 0.1 * np.sin(2.0 * math.pi * 1000.0 * t)).astype(np.float32)
            out_dc = mic.process(blk)
        assert abs(float(np.mean(out_dc))) < 0.005

        # Bypass returns raw unmodified
        mic.set_enabled(False)
        raw_bias = np.full(64, 0.33, dtype=np.float32)
        np.testing.assert_allclose(mic.process(raw_bias), raw_bias)

    def test_virtual_output_cap_clip_guard_and_audition_clone_isolation(self) -> None:
        out_node = VirtualOutputNode(sample_rate=48000)
        assert out_node.set_parameter("outputCap", -40.0).is_err()
        assert out_node.set_parameter("gain", 12.0412).is_ok()  # 4x
        assert out_node.set_parameter("outputCap", -12.0412).is_ok()  # 0.25 ceiling

        hot = np.full(128, 0.4, dtype=np.float32)
        processed = out_node.process(hot)
        # 0.4 * 4 = 1.6 -> exceeds both 1.0 hardware limit and 0.25 cap
        np.testing.assert_allclose(processed, 0.25, atol=1e-4)
        telem = out_node.get_telemetry().to_dict()["custom_metrics"]
        assert telem[IoNodeTelemetryKeys.IS_CLIPPING] is True
        assert telem[IoNodeTelemetryKeys.CAP_ENGAGED] is True
        assert out_node.get_clipped_samples() == 128

        # Audition clone inherits params cleanly and stays isolated after clear/mutate
        clone = out_node.create_audition_clone()
        assert isinstance(clone, VirtualOutputNode)
        assert clone.set_parameter("gainSmoothMs", 0.0).is_ok()
        assert clone.set_parameter("outputCap", 0.0).is_ok()
        assert out_node.get_parameter("outputCap").get_data() == -12.0412

        # NaN/Inf scrubbed safely without poison
        poison = np.array([0.1, float("nan"), float("inf")] + [0.0] * 61, dtype=np.float32)
        safe = out_node.process(poison)
        assert np.all(np.isfinite(safe))

    def test_sync_from_preserves_dc_state_and_smooth_gain_ramp(self) -> None:
        primary_in = MicInputNode(sample_rate=48000)
        clone_in = primary_in.create_audition_clone()
        assert isinstance(clone_in, MicInputNode)

        t = np.arange(128, dtype=np.float32) / 48000.0
        tone = (0.25 + 0.15 * np.sin(2.0 * math.pi * 300.0 * t)).astype(np.float32)
        for _ in range(20):
            clone_in.process(tone)

        dc_before = clone_in._dc_filter.get_dc_estimate()
        assert abs(dc_before) > 0.05

        primary_in.set_parameter("trim", 6.0)
        clone_in.sync_from(primary_in)
        assert abs(clone_in._dc_filter.get_dc_estimate() - dc_before) < 1e-6

        after = clone_in.process(tone)
        # Gain should ramp smoothly upward without snapping back to 1.0 -> DC step jump
        assert abs(float(after[0])) < 0.25
        assert np.all(np.isfinite(after))

        primary_out = VirtualOutputNode(sample_rate=48000)
        clone_out = primary_out.create_audition_clone()
        assert isinstance(clone_out, VirtualOutputNode)
        clone_out.process((0.2 * np.sin(2.0 * math.pi * 440.0 * t)).astype(np.float32))
        primary_out.set_parameter("gain", -6.0)
        clone_out.sync_from(primary_out)
        assert clone_out._gain.has_processed_block() is True
        assert clone_out._gain.get_current_linear() > 0.75
