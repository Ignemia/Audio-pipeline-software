"""Capability interfaces, loopback resolver, and controller decoupling (refactor stage S3.2)."""

import ast
from pathlib import Path

import numpy as np

from src.audio import LoopbackTargetResolver, WasapiLoopbackConstants
from src.dsp_core import CalibrationResult, ICalibratable, ILoopbackConsumer, IReferenceAwareNode
from src.dsp_nodes.aec import AecParamKeys, EchoCancellationNode
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from src.dsp_nodes.mic_input import MicInputNode


class CapabilityTestConstants:
    """Shared geometry for capability tests."""

    RATE: int = 48000
    BLOCK: int = 128
    CAL_MS: float = 600.0
    CAL_NOISE_RMS: float = 0.006
    CAL_SEED: int = 5
    CUSTOM_DEVICE: str = "speakers-xyz"
    HOST_DIRS: tuple = ("src/api", "src/config", "src/audio", "src/visualizer")
    NODE_PACKAGE: str = "src.dsp_nodes"
    NODE_CLASS_SUFFIX: str = "Node"


class TestCapabilityContracts:
    """Concrete nodes satisfy the capability interfaces they declare."""

    def test_gate_is_calibratable_only(self) -> None:
        gate = NoiseGateNode(sample_rate=CapabilityTestConstants.RATE)
        assert isinstance(gate, ICalibratable)
        assert not isinstance(gate, ILoopbackConsumer)

    def test_aec_is_loopback_consumer_and_reference_aware(self) -> None:
        aec = EchoCancellationNode(sample_rate=CapabilityTestConstants.RATE)
        assert isinstance(aec, ILoopbackConsumer)
        assert isinstance(aec, IReferenceAwareNode)
        assert not isinstance(aec, ICalibratable)
        assert isinstance(aec.m_is_loopback_required(), bool)
        assert aec.m_get_reference_device() == "default"

    def test_gate_calibration_result_uses_node_keys(self) -> None:
        gate = NoiseGateNode(sample_rate=CapabilityTestConstants.RATE)
        assert gate.m_consume_calibration_result() is None
        assert gate.m_start_calibration(CapabilityTestConstants.CAL_MS).m_is_ok()
        rng = np.random.default_rng(CapabilityTestConstants.CAL_SEED)
        noise = (
            rng.normal(0.0, CapabilityTestConstants.CAL_NOISE_RMS, CapabilityTestConstants.RATE)
        ).astype(np.float32)
        for idx in range(
            0, noise.shape[0] - CapabilityTestConstants.BLOCK + 1, CapabilityTestConstants.BLOCK
        ):
            gate.m_process(noise[idx : idx + CapabilityTestConstants.BLOCK].copy())
        result = gate.m_consume_calibration_result()
        assert isinstance(result, CalibrationResult)
        params = result.m_get_params()
        assert set(params) == {GateParamKeys.THRESH, GateParamKeys.CLOSE_THRESH}
        assert params[GateParamKeys.CLOSE_THRESH] < params[GateParamKeys.THRESH]
        assert gate.m_consume_calibration_result() is None

    def test_calibration_result_returns_copy(self) -> None:
        result = CalibrationResult({"a": 1.0})
        result.m_get_params()["a"] = 9.0
        assert result.m_get_params() == {"a": 1.0}


class TestLoopbackTargetResolver:
    """One decision table for loopback."""

    def test_missing_or_non_consumer_node_is_idle_default(self) -> None:
        for node in (None, MicInputNode(sample_rate=CapabilityTestConstants.RATE)):
            target = LoopbackTargetResolver.s_Resolve(node, True)
            assert target.m_device == WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
            assert target.m_should_run is False

    def test_consumer_decision_table(self) -> None:
        aec = EchoCancellationNode(sample_rate=CapabilityTestConstants.RATE)
        aec.m_set_parameter(AecParamKeys.REF_DEVICE, CapabilityTestConstants.CUSTOM_DEVICE)
        on = LoopbackTargetResolver.s_Resolve(aec, True)
        assert on.m_should_run is True and on.m_device == CapabilityTestConstants.CUSTOM_DEVICE
        unused = LoopbackTargetResolver.s_Resolve(aec, False)
        assert (
            unused.m_should_run is False
            and unused.m_device == CapabilityTestConstants.CUSTOM_DEVICE
        )
        aec.m_set_parameter(AecParamKeys.CANCEL_SPEAKER_LOOP, False)
        assert LoopbackTargetResolver.s_Resolve(aec, True).m_should_run is False
        aec.m_set_parameter(AecParamKeys.CANCEL_SPEAKER_LOOP, True)
        aec.m_set_enabled(False)
        assert LoopbackTargetResolver.s_Resolve(aec, True).m_should_run is False


class TestNoConcreteNodeImports:
    """Host packages depend on capabilities, never on concrete node classes."""

    def test_host_packages_import_no_node_classes(self) -> None:
        repo = Path(__file__).resolve().parents[2]
        offenders: list = []
        for rel in CapabilityTestConstants.HOST_DIRS:
            for path in sorted((repo / rel).rglob("*.py")):
                tree = ast.parse(path.read_text(encoding="utf-8"))
                for node in ast.walk(tree):
                    if isinstance(node, ast.ImportFrom) and (node.module or "").startswith(
                        CapabilityTestConstants.NODE_PACKAGE
                    ):
                        for alias in node.names:
                            if alias.name.endswith(CapabilityTestConstants.NODE_CLASS_SUFFIX):
                                offenders.append(f"{path.relative_to(repo)}:{alias.name}")
        assert offenders == []
