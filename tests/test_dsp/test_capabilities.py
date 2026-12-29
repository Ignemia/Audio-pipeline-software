"""Capability interfaces and calibration contract tests (refactor stage S3.2)."""

import numpy as np

from src.dsp_core import CalibrationResult, ICalibratable, ILoopbackConsumer, IReferenceAwareNode
from src.dsp_nodes.aec import EchoCancellationNode
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from tests.support.capability_test_constants import CapabilityTestConstants


class TestCapabilityContracts:
    """Concrete nodes satisfy the capability interfaces they declare."""

    def test_gate_is_calibratable_only(self) -> None:
        """Verify NoiseGateNode implements ICalibratable but not ILoopbackConsumer."""
        try:
            gate = NoiseGateNode(sample_rate=CapabilityTestConstants.RATE)
            assert isinstance(gate, ICalibratable)
            assert not isinstance(gate, ILoopbackConsumer)
        except Exception:
            raise
        finally:
            pass

    def test_aec_is_loopback_consumer_and_reference_aware(self) -> None:
        """Verify EchoCancellationNode implements loopback and reference contracts."""
        try:
            aec = EchoCancellationNode(sample_rate=CapabilityTestConstants.RATE)
            assert isinstance(aec, ILoopbackConsumer)
            assert isinstance(aec, IReferenceAwareNode)
            assert not isinstance(aec, ICalibratable)
            assert isinstance(aec.m_is_loopback_required(), bool)
            assert aec.m_get_reference_device() == "default"
        except Exception:
            raise
        finally:
            pass

    def test_gate_calibration_result_uses_node_keys(self) -> None:
        """Verify calibration emits typed CalibrationResult with GateParamKeys."""
        try:
            gate = NoiseGateNode(sample_rate=CapabilityTestConstants.RATE)
            assert gate.m_consume_calibration_result() is None
            assert gate.m_start_calibration(CapabilityTestConstants.CAL_MS).m_is_ok()
            rng = np.random.default_rng(CapabilityTestConstants.CAL_SEED)
            noise = (
                rng.normal(
                    0.0, CapabilityTestConstants.CAL_NOISE_RMS, CapabilityTestConstants.RATE
                )
            ).astype(np.float32)
            for idx in range(
                0,
                noise.shape[0] - CapabilityTestConstants.BLOCK + 1,
                CapabilityTestConstants.BLOCK,
            ):
                gate.m_process(noise[idx : idx + CapabilityTestConstants.BLOCK].copy())
            result = gate.m_consume_calibration_result()
            assert isinstance(result, CalibrationResult)
            params = result.m_get_params()
            assert set(params) == {GateParamKeys.THRESH, GateParamKeys.CLOSE_THRESH}
            assert params[GateParamKeys.CLOSE_THRESH] < params[GateParamKeys.THRESH]
            assert gate.m_consume_calibration_result() is None
        except Exception:
            raise
        finally:
            pass

    def test_calibration_result_returns_copy(self) -> None:
        """Verify m_get_params returns a defensive copy."""
        try:
            result = CalibrationResult({"a": 1.0})
            result.m_get_params()["a"] = 9.0
            assert result.m_get_params() == {"a": 1.0}
        except Exception:
            raise
        finally:
            pass
