"""Unit and black-box tests for AudioNode base class, ServiceResult, and NodeTelemetry."""

import unittest
from typing import Any

import numpy as np

from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    NodeConfigMode,
    NodeTelemetry,
    ServiceResult,
    StatusCode,
    TelemetryKeys,
)


class DummyGainNode(AudioNode):
    """Concrete test AudioNode that applies a scalar gain multiplier."""

    PARAM_GAIN: str = "gain"

    def __init__(
        self,
        node_id: str = "dummy_gain",
        name: str = "Dummy Gain Node",
        default_gain: float = 2.0,
    ) -> None:
        super().__init__(node_id=node_id, name=name)
        self.m_set_parameter(self.PARAM_GAIN, default_gain)

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        gain_res = self.m_get_parameter(self.PARAM_GAIN)
        gain_val = float(str(gain_res.m_get_data() or 1.0))
        return audio_buffer * gain_val


class TestServiceResult(unittest.TestCase):
    """Test suite verifying ServiceResult factory methods, accessors, and error handling."""

    def test_ok_result(self) -> None:
        """Verify successful ServiceResult properties."""
        res: ServiceResult[int] = ServiceResult.s_Ok(42, "Operation completed")
        self.assertTrue(res.m_is_ok())
        self.assertFalse(res.m_is_err())
        self.assertEqual(res.m_get_data(), 42)
        self.assertEqual(res.m_get_code(), StatusCode.OK)
        self.assertEqual(res.m_get_message(), "Operation completed")

        d = res.m_to_dict()
        self.assertTrue(d["success"])
        self.assertEqual(d["code"], StatusCode.OK.value)
        self.assertEqual(d["data"], 42)

    def test_err_result(self) -> None:
        """Verify failed ServiceResult properties and custom status codes."""
        res: ServiceResult[object] = ServiceResult.s_Err(
            "Invalid buffer size",
            code=StatusCode.INVALID_PARAMETER,
        )
        self.assertFalse(res.m_is_ok())
        self.assertTrue(res.m_is_err())
        self.assertIsNone(res.m_get_data())
        self.assertEqual(res.m_get_code(), StatusCode.INVALID_PARAMETER)
        self.assertEqual(res.m_get_message(), "Invalid buffer size")

        d = res.m_to_dict()
        self.assertFalse(d["success"])
        self.assertEqual(d["code"], StatusCode.INVALID_PARAMETER.value)


class TestNodeTelemetry(unittest.TestCase):
    """Test suite verifying telemetry metrics, time unit conversions, and serialization."""

    def setUp(self) -> None:
        self.telemetry = NodeTelemetry(node_id="test_node")

    def test_timing_conversions(self) -> None:
        """Verify nanoseconds to microseconds and milliseconds conversions."""
        # 1,500,000 ns = 1,500 us = 1.5 ms
        self.telemetry.m_update_timing(1_500_000)
        self.assertEqual(self.telemetry.m_get_execution_time_ns(), 1_500_000)
        self.assertAlmostEqual(self.telemetry.m_get_execution_time_us(), 1500.0)
        self.assertAlmostEqual(self.telemetry.m_get_execution_time_ms(), 1.5)

    def test_levels_and_custom_metrics(self) -> None:
        """Verify peak/RMS tracking and custom metric dictionary additions."""
        self.telemetry.m_update_levels(peak_dbfs=-3.2, rms_dbfs=-14.5)
        self.assertAlmostEqual(self.telemetry.m_get_peak_dbfs(), -3.2)
        self.assertAlmostEqual(self.telemetry.m_get_rms_dbfs(), -14.5)

        self.telemetry.m_set_custom_metric("reduction_db", 6.0)
        self.telemetry.m_set_bypassed(True)
        self.assertTrue(self.telemetry.m_is_bypassed())

        d = self.telemetry.m_to_dict()
        self.assertEqual(d[TelemetryKeys.NODE_ID], "test_node")
        self.assertEqual(d[TelemetryKeys.PEAK_DBFS], -3.2)
        self.assertEqual(d[TelemetryKeys.RMS_DBFS], -14.5)
        self.assertTrue(d[TelemetryKeys.IS_BYPASSED])
        self.assertEqual(d[TelemetryKeys.CUSTOM_METRICS]["reduction_db"], 6.0)


class TestAudioNodeContract(unittest.TestCase):
    """Test suite verifying AudioNode abstract base class enforcement and lifecycle."""

    def test_cannot_instantiate_abstract_base_directly(self) -> None:
        """Verify that AudioNode cannot be instantiated directly without _process_core."""
        with self.assertRaises(TypeError):
            cls_ref: Any = AudioNode
            cls_ref("raw_id", "Raw Name")

    def test_concrete_node_lifecycle_and_getters(self) -> None:
        """Verify node identification, mode, and sample rate defaults."""
        node = DummyGainNode(node_id="gain_1", name="Gain Stage 1", default_gain=3.0)
        self.assertEqual(node.m_get_node_id(), "gain_1")
        self.assertEqual(node.m_get_name(), "Gain Stage 1")
        self.assertTrue(node.m_is_enabled())
        self.assertEqual(node.m_get_config_mode(), NodeConfigMode.BASIC)
        self.assertEqual(node.m_get_sample_rate(), DspBaseConstants.DEFAULT_SAMPLE_RATE)

    def test_mode_switching(self) -> None:
        """Verify switching between Basic and Advanced config modes."""
        node = DummyGainNode()
        self.assertEqual(node.m_get_config_mode(), NodeConfigMode.BASIC)
        self.assertTrue(node.m_set_config_mode(NodeConfigMode.ADVANCED))
        self.assertEqual(node.m_get_config_mode(), NodeConfigMode.ADVANCED)

    def test_parameter_get_and_set(self) -> None:
        """Verify parameter storage, retrieval, and error reporting on missing keys."""
        node = DummyGainNode(default_gain=2.5)
        get_res = node.m_get_parameter("gain")
        self.assertTrue(get_res.m_is_ok())
        self.assertEqual(get_res.m_get_data(), 2.5)

        set_res = node.m_set_parameter("gain", 4.0)
        self.assertTrue(set_res.m_is_ok())
        self.assertEqual(node.m_get_parameter("gain").m_get_data(), 4.0)

        missing_res = node.m_get_parameter("non_existent")
        self.assertTrue(missing_res.m_is_err())
        self.assertEqual(missing_res.m_get_code(), StatusCode.INVALID_PARAMETER)

    def test_sample_rate_validation(self) -> None:
        """Verify sample rate boundary validation and state reset."""
        node = DummyGainNode()

        # Valid rates
        ok_res = node.m_set_sample_rate(96000)
        self.assertTrue(ok_res.m_is_ok())
        self.assertEqual(node.m_get_sample_rate(), 96000)

        # Rate too low
        low_res = node.m_set_sample_rate(4000)
        self.assertTrue(low_res.m_is_err())
        self.assertEqual(low_res.m_get_code(), StatusCode.INVALID_PARAMETER)
        self.assertEqual(node.m_get_sample_rate(), 96000)

        # Rate too high
        high_res = node.m_set_sample_rate(384000)
        self.assertTrue(high_res.m_is_err())
        self.assertEqual(high_res.m_get_code(), StatusCode.INVALID_PARAMETER)
        self.assertEqual(node.m_get_sample_rate(), 96000)

    def test_processing_and_timing_telemetry(self) -> None:
        """Verify that process() computes output and updates nanosecond telemetry."""
        node = DummyGainNode(default_gain=2.0)
        input_signal = np.array([0.1, -0.2, 0.5, 0.8], dtype=np.float32)

        output_signal = node.m_process(input_signal)
        expected = np.array([0.2, -0.4, 1.0, 1.6], dtype=np.float32)
        np.testing.assert_allclose(output_signal, expected, rtol=1e-5)

        telemetry = node.m_get_telemetry()
        self.assertFalse(telemetry.m_is_bypassed())
        self.assertGreaterEqual(telemetry.m_get_execution_time_ns(), 0)

    def test_bypass_behavior_returns_unmodified_signal(self) -> None:
        """Verify that disabling the node returns the identical input buffer with zero timing."""
        node = DummyGainNode(default_gain=5.0)
        node.m_set_enabled(False)
        self.assertFalse(node.m_is_enabled())

        input_signal = np.array([0.2, 0.4, -0.6], dtype=np.float32)
        output_signal = node.m_process(input_signal)

        # Signal must be completely unchanged by gain
        np.testing.assert_array_equal(output_signal, input_signal)
        self.assertTrue(node.m_get_telemetry().m_is_bypassed())
        self.assertEqual(node.m_get_telemetry().m_get_execution_time_ns(), 0)


if __name__ == "__main__":
    unittest.main()
