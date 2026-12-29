"""Unit tests for MicInputNode and VirtualOutputNode (Milestone 09, Task 9-001)."""

import math

import numpy as np
import pytest

from src.dsp_core import NodeImplementationStatus, StatusCode
from src.dsp_nodes.io_common import (
    IoNodeConstants,
    IoNodeParamKeys,
    IoNodeTelemetryKeys,
    IoPresetCatalog,
)
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.passthrough import PassthroughAudioNode, PassthroughConstants
from src.dsp_nodes.virtual_output import VirtualOutputNode


class TestIoNodes:
    """Verifies DC removal, digital trim, smoothing, 180 deg phase invert, outputCap, & meters."""

    @classmethod
    def c_DcEstimate(cls, node: MicInputNode) -> float:
        """Return the DC offset estimate that the node published for its last block."""
        try:
            metrics = node.m_get_telemetry().m_to_dict()["custom_metrics"]
            return float(metrics[IoNodeTelemetryKeys.DC_OFFSET_EST])
        except Exception:
            raise
        finally:
            pass

    def test_mic_input_trim_dc_blocker_phase_invert_and_reset(self) -> None:
        """Verify MicInput validation, gain scaling, phase invert, DC blocker, and bypass."""
        try:
            mic = MicInputNode(sample_rate=48000)
            assert mic.m_is_implemented() is True
            assert mic.m_get_implementation_status() == NodeImplementationStatus.IMPLEMENTED

            assert mic.m_set_parameter("trim", True).m_get_code() == StatusCode.INVALID_PARAMETER
            assert mic.m_set_parameter("trim", 30.0).m_is_err()
            assert mic.m_set_parameter("dcBlock", "on").m_is_err()
            assert mic.m_set_parameter("phaseInvert", 1).m_is_err()
            assert mic.m_set_parameter("gainSmoothMs", -1.0).m_is_err()

            assert mic.m_set_parameter("dcBlock", False).m_is_ok()
            assert mic.m_set_parameter("trim", 6.0206).m_is_ok()
            x = np.full(128, 0.25, dtype=np.float32)
            y = mic.m_process(x)
            np.testing.assert_allclose(y, 0.5, atol=1e-4)

            assert mic.m_set_parameter("gainSmoothMs", 0.0).m_is_ok()
            assert mic.m_set_parameter("phaseInvert", True).m_is_ok()
            y_inv = mic.m_process(x)
            np.testing.assert_allclose(y_inv, -0.5, atol=1e-4)

            mic.m_reset()
            assert mic.m_set_parameter("trim", 0.0).m_is_ok()
            assert mic.m_set_parameter("phaseInvert", False).m_is_ok()
            assert mic.m_set_parameter("dcBlock", True).m_is_ok()
            t = np.arange(128, dtype=np.float32) / 48000.0
            out_dc = np.zeros(128, dtype=np.float32)
            for _ in range(200):
                blk = (0.4 + 0.1 * np.sin(2.0 * math.pi * 1000.0 * t)).astype(np.float32)
                out_dc = mic.m_process(blk)
            assert abs(float(np.mean(out_dc))) < 0.005

            mic.m_set_enabled(False)
            raw_bias = np.full(64, 0.33, dtype=np.float32)
            for _ in range(48000 * 20 // 1000 // 64 + 2):  # KD-023: 20 ms blend to the raw signal
                mic.m_process(raw_bias)
            np.testing.assert_allclose(mic.m_process(raw_bias), raw_bias)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("trim_db", "expected"), [(-6.0206, -0.125), (6.0206, -0.25)])
    def test_the_fault_fallback_keeps_the_polarity(self, trim_db: float, expected: float) -> None:
        """An inverted microphone stays inverted while a fault is covered, and never louder."""
        try:
            mic = MicInputNode(sample_rate=48000)
            assert mic.m_set_parameter("phaseInvert", True).m_is_ok()
            assert mic.m_set_parameter("trim", trim_db).m_is_ok()
            covered = mic.m_fault_fallback(np.full(64, 0.25, dtype=np.float32))
            np.testing.assert_allclose(covered, expected, atol=1e-4)
        except Exception:
            raise
        finally:
            pass

    def test_virtual_output_cap_clip_guard_and_audition_clone_isolation(self) -> None:
        """Verify outputCap ceiling clamping, clip metrics, clone isolation, and NaN scrubbing."""
        try:
            out_node = VirtualOutputNode(sample_rate=48000)
            assert out_node.m_set_parameter("outputCap", -40.0).m_is_err()
            assert out_node.m_set_parameter("gain", 12.0412).m_is_ok()
            assert out_node.m_set_parameter("outputCap", -12.0412).m_is_ok()

            hot = np.full(128, 0.4, dtype=np.float32)
            processed = out_node.m_process(hot)
            np.testing.assert_allclose(processed, 0.25, atol=1e-4)
            telem = out_node.m_get_telemetry().m_to_dict()["custom_metrics"]
            assert telem[IoNodeTelemetryKeys.IS_CLIPPING] is True
            assert telem[IoNodeTelemetryKeys.CAP_ENGAGED] is True
            assert out_node.m_get_clipped_samples() == 128

            clone = out_node.m_create_audition_clone()
            assert isinstance(clone, VirtualOutputNode)
            assert clone.m_get_all_parameters() == out_node.m_get_all_parameters()
            assert clone.m_get_parameter("outputCap").m_get_data() == -12.0412
            assert clone.m_set_parameter("gainSmoothMs", 0.0).m_is_ok()
            assert clone.m_set_parameter("outputCap", 0.0).m_is_ok()
            assert out_node.m_get_parameter("outputCap").m_get_data() == -12.0412

            poison = np.array([0.1, float("nan"), float("inf")] + [0.0] * 61, dtype=np.float32)
            safe = out_node.m_process(poison)
            assert np.all(np.isfinite(safe))
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("key", ["gain", "gainSmoothMs"])
    @pytest.mark.parametrize("bad", [float("nan"), True, "loud", -1000.0, 1000.0])
    def test_virtual_output_refuses_bad_gain_values(self, key: str, bad: object) -> None:
        """A refused gain or smoothing time reports why and keeps the old value."""
        try:
            out_node = VirtualOutputNode(sample_rate=48000)
            assert out_node.m_set_parameter(key, 3.0).m_is_ok()
            result = out_node.m_set_parameter(key, bad)
            assert result.m_is_err()
            assert result.m_get_code() == StatusCode.INVALID_PARAMETER
            assert out_node.m_get_all_parameters()[key] == 3.0
        except Exception:
            raise
        finally:
            pass

    def test_sync_from_preserves_dc_state_and_smooth_gain_ramp(self) -> None:
        """Verify m_sync_from keeps DC estimator and gain ramp continuous."""
        try:
            primary_in = MicInputNode(sample_rate=48000)
            clone_in = primary_in.m_create_audition_clone()
            assert isinstance(clone_in, MicInputNode)
            twin_in = MicInputNode(sample_rate=48000)  # same signal, never synced

            t = np.arange(128, dtype=np.float32) / 48000.0
            tone = (0.25 + 0.15 * np.sin(2.0 * math.pi * 300.0 * t)).astype(np.float32)
            for _ in range(20):
                clone_in.m_process(tone)
                twin_in.m_process(tone)

            dc_before = self.c_DcEstimate(clone_in)
            assert abs(dc_before) > 0.05

            primary_in.m_set_parameter("trim", 6.0)
            assert clone_in.m_sync_from(primary_in)
            assert clone_in.m_get_all_parameters()["trim"] == 6.0
            after = clone_in.m_process(tone)
            twin_in.m_process(tone)
            assert abs(self.c_DcEstimate(clone_in) - self.c_DcEstimate(twin_in)) < 1e-6
            assert abs(float(after[0])) < 0.25
            assert np.all(np.isfinite(after))

            primary_out = VirtualOutputNode(sample_rate=48000)
            clone_out = primary_out.m_create_audition_clone()
            assert isinstance(clone_out, VirtualOutputNode)
            clone_out.m_process((0.2 * np.sin(2.0 * math.pi * 440.0 * t)).astype(np.float32))
            primary_out.m_set_parameter("gain", -6.0)
            assert clone_out.m_sync_from(primary_out)
            assert clone_out.m_get_all_parameters()["gain"] == -6.0
            synced = (0.2 * np.sin(2.0 * math.pi * 440.0 * t)).astype(np.float32)
            faded = clone_out.m_process(synced)
            assert abs(float(faded[8])) > 0.75 * abs(float(synced[8]))  # ramps, never jumps
        except Exception:
            raise
        finally:
            pass

    def test_io_presets_are_accepted_by_their_nodes(self) -> None:
        """Verify all I/O presets apply cleanly to MicInputNode and VirtualOutputNode."""
        try:
            mic = MicInputNode(sample_rate=48000)
            out = VirtualOutputNode(sample_rate=48000)
            for params in IoPresetCatalog.INPUT_PRESETS.values():
                assert all(mic.m_set_parameter(k, v).m_is_ok() for k, v in params.items())
            for params in IoPresetCatalog.OUTPUT_PRESETS.values():
                assert all(out.m_set_parameter(k, v).m_is_ok() for k, v in params.items())
            assert IoNodeConstants.MIN_GAIN_DB < 0.0 < IoNodeConstants.MAX_GAIN_DB
        except Exception:
            raise
        finally:
            pass

    def test_passthrough_param_names_and_ranges(self) -> None:
        """Verify PassthroughAudioNode parameter range and type validation."""
        try:
            node = PassthroughAudioNode("comp", "Comp", sample_rate=48000)
            assert node.m_set_parameter(
                IoNodeParamKeys.TRIM, PassthroughConstants.MAX_GAIN_DB
            ).m_is_ok()
            assert node.m_set_parameter(
                IoNodeParamKeys.TRIM, PassthroughConstants.MAX_GAIN_DB + 1.0
            ).m_is_err()
            assert node.m_set_parameter(IoNodeParamKeys.PHASE_INVERT, "yes").m_is_err()
            assert node.m_set_parameter(IoNodeParamKeys.OUTPUT_CAP, 5.0).m_is_err()
        except Exception:
            raise
        finally:
            pass
