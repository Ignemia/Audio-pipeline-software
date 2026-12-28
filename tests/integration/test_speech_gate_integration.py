"""Integration: speech_gate mid-chain in the real pipeline (placement after aec and gate)."""

import numpy as np
import pytest

from src.config import RuntimeEnvironmentMode
from tests.integration.scenario import Scenario
from tests.integration.utils import Integration_Run_Pipeline
from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

pytestmark = pytest.mark.integration


class TestSpeechGateIntegration:
    """The full workstation graph with the speech gate is finite, repeatable, with telemetry."""

    def test_pipeline_with_speech_gate_is_finite_and_deterministic(self) -> None:
        """Two runs of the full graph are bit-identical and every node reports telemetry."""
        try:
            M13PlanLoader.s_Require(K.MODULE_NODES, "SpeechGateNode")
            mic = Scenario.s_Mic()
            ref = Scenario.s_Reference()[: mic.shape[0]]
            first, graph = Integration_Run_Pipeline(
                RuntimeEnvironmentMode.FULL_WORKSTATION, mic, ref
            )
            second, _ = Integration_Run_Pipeline(RuntimeEnvironmentMode.FULL_WORKSTATION, mic, ref)
            assert np.isfinite(first).all()
            np.testing.assert_array_equal(first, second)
            gate = graph.m_get_node("speech_gate").m_get_data()
            assert gate is not None and isinstance(gate.m_get_telemetry().m_to_dict(), dict)
        except Exception:
            raise
        finally:
            pass
