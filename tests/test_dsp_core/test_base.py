"""Unit tests for AudioNode abstract contract, lifecycle, parameters, and bypass."""

from typing import Any

import numpy as np
import pytest

from src.dsp_core import AudioNode, DspBaseConstants, NodeConfigMode, StatusCode
from tests.support.dummy_gain_node import DummyGainNode


class TestAudioNodeContract:
    """Test suite verifying AudioNode abstract base class enforcement and lifecycle."""

    def test_cannot_instantiate_abstract_base_directly(self) -> None:
        """Verify that AudioNode cannot be instantiated directly without m_process_core."""
        try:
            with pytest.raises(TypeError):
                cls_ref: Any = AudioNode
                cls_ref("raw_id", "Raw Name")
        except Exception:
            raise
        finally:
            pass

    def test_concrete_node_lifecycle_and_getters(self) -> None:
        """Verify node identification, mode, and sample rate defaults."""
        try:
            node = DummyGainNode(node_id="gain_1", name="Gain Stage 1", default_gain=3.0)
            assert node.m_get_node_id() == "gain_1"
            assert node.m_get_name() == "Gain Stage 1"
            assert node.m_is_enabled() is True
            assert node.m_get_config_mode() == NodeConfigMode.BASIC
            assert node.m_get_sample_rate() == DspBaseConstants.DEFAULT_SAMPLE_RATE
        except Exception:
            raise
        finally:
            pass

    def test_mode_switching(self) -> None:
        """Verify switching between Basic and Advanced config modes."""
        try:
            node = DummyGainNode()
            assert node.m_get_config_mode() == NodeConfigMode.BASIC
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED) is True
            assert node.m_get_config_mode() == NodeConfigMode.ADVANCED
        except Exception:
            raise
        finally:
            pass

    def test_parameter_get_and_set(self) -> None:
        """Verify parameter storage, retrieval, and error reporting on missing keys."""
        try:
            node = DummyGainNode(default_gain=2.5)
            get_res = node.m_get_parameter("gain")
            assert get_res.m_is_ok()
            assert get_res.m_get_data() == 2.5

            set_res = node.m_set_parameter("gain", 4.0)
            assert set_res.m_is_ok()
            assert node.m_get_parameter("gain").m_get_data() == 4.0

            missing_res = node.m_get_parameter("non_existent")
            assert missing_res.m_is_err()
            assert missing_res.m_get_code() == StatusCode.INVALID_PARAMETER
        except Exception:
            raise
        finally:
            pass

    def test_sample_rate_validation(self) -> None:
        """Verify sample rate boundary validation and state preserve."""
        try:
            node = DummyGainNode()

            ok_res = node.m_set_sample_rate(96000)
            assert ok_res.m_is_ok()
            assert node.m_get_sample_rate() == 96000

            low_res = node.m_set_sample_rate(4000)
            assert low_res.m_is_err()
            assert low_res.m_get_code() == StatusCode.INVALID_PARAMETER
            assert node.m_get_sample_rate() == 96000

            high_res = node.m_set_sample_rate(384000)
            assert high_res.m_is_err()
            assert high_res.m_get_code() == StatusCode.INVALID_PARAMETER
            assert node.m_get_sample_rate() == 96000
        except Exception:
            raise
        finally:
            pass

    def test_processing_and_timing_telemetry(self) -> None:
        """Verify that m_process() computes output and updates nanosecond telemetry."""
        try:
            node = DummyGainNode(default_gain=2.0)
            input_signal = np.array([0.1, -0.2, 0.5, 0.8], dtype=np.float32)

            output_signal = node.m_process(input_signal)
            expected = np.array([0.2, -0.4, 1.0, 1.6], dtype=np.float32)
            np.testing.assert_allclose(output_signal, expected, rtol=1e-5)

            telemetry = node.m_get_telemetry()
            assert not telemetry.m_is_bypassed()
            assert telemetry.m_get_execution_time_ns() >= 0
        except Exception:
            raise
        finally:
            pass

    def test_bypass_behavior_returns_unmodified_signal(self) -> None:
        """Verify that disabling the node returns identical input with zero timing."""
        try:
            node = DummyGainNode(default_gain=5.0)
            node.m_set_enabled(False)
            assert not node.m_is_enabled()

            input_signal = np.array([0.2, 0.4, -0.6], dtype=np.float32)
            output_signal = node.m_process(input_signal)

            np.testing.assert_array_equal(output_signal, input_signal)
            assert node.m_get_telemetry().m_is_bypassed()
            assert node.m_get_telemetry().m_get_execution_time_ns() == 0
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_reset_is_not_reported_as_success(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A new sample rate with a node that cannot reset is an error."""
        try:
            node = DummyGainNode()
            monkeypatch.setattr(node, "m_reset", lambda: False)
            result = node.m_set_sample_rate(44100)
            assert result.m_is_err()
            assert node.m_get_sample_rate() == 44100
        except Exception:
            raise
        finally:
            pass

    def test_a_refused_mode_or_switch_ends_the_batch(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The batch reports the refusal instead of 'applied'."""
        try:
            node = DummyGainNode()
            monkeypatch.setattr(node, "m_set_config_mode", lambda _mode: False)
            assert node.m_apply_parameter_batch({}, mode=NodeConfigMode.ADVANCED).m_is_err()
            monkeypatch.setattr(node, "m_set_enabled", lambda _enabled: False)
            assert node.m_apply_parameter_batch({}, enabled=False).m_is_err()
        except Exception:
            raise
        finally:
            pass
