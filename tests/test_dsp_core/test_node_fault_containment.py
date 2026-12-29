"""AudioNode fault containment: fail-over output, circuit breaker, half-open re-arm."""

import numpy as np
import pytest

from tests.support.failing_node import FailingNode
from tests.support.fault_test_constants import FaultTestConstants
from tests.test_dsp_core.utils import Dsp_Fault_Tone


class TestAudioNodeContainment:
    """AudioNode.process never raises and degrades per block, then per node."""

    @pytest.mark.expects_node_faults
    def test_failing_block_passes_input_through_instead_of_raising(self) -> None:
        """Verify single block error falls back to passthrough without raising."""
        try:
            node = FailingNode()
            block = Dsp_Fault_Tone()
            out = node.m_process(block)
            np.testing.assert_array_equal(out, block)
            assert node.m_get_fault_state().m_get_total_failures() == 1
            assert node.m_get_telemetry().m_is_bypassed()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_trips_then_skips_core_until_params_change(self) -> None:
        """Verify tripped node skips core execution until a parameter update rearms it."""
        try:
            node = FailingNode()
            block = Dsp_Fault_Tone()
            for _ in range(FaultTestConstants.LIMIT + 5):
                np.testing.assert_array_equal(node.m_process(block), block)
            assert node.m_get_fault_state().m_is_tripped()
            assert node.m_calls == FaultTestConstants.LIMIT
            assert node.m_get_fault_state().m_get_total_failures() == FaultTestConstants.LIMIT

            node.m_broken = False
            node.m_process(block)
            assert node.m_calls == FaultTestConstants.LIMIT

            assert node.m_set_parameter(
                FaultTestConstants.PARAM_KEY, FaultTestConstants.PARAM_VALUE
            )
            node.m_process(block)
            assert node.m_calls == FaultTestConstants.LIMIT + 1
            assert not node.m_get_fault_state().m_is_tripped()
            assert not node.m_get_telemetry().m_is_bypassed()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_half_open_trial_failure_retrips_immediately(self) -> None:
        """Verify failing during half-open trial re-trips the breaker immediately."""
        try:
            node = FailingNode()
            block = Dsp_Fault_Tone()
            for _ in range(FaultTestConstants.LIMIT):
                node.m_process(block)
            assert node.m_get_fault_state().m_is_tripped()
            node.m_set_enabled(True)
            node.m_process(block)
            assert node.m_get_fault_state().m_is_tripped()
            assert node.m_calls == FaultTestConstants.LIMIT + 1
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_reset_closes_the_breaker(self) -> None:
        """Verify m_reset closes an open fault breaker."""
        try:
            node = FailingNode()
            for _ in range(FaultTestConstants.LIMIT):
                node.m_process(Dsp_Fault_Tone())
            node.m_broken = False
            assert node.m_reset()
            node.m_process(Dsp_Fault_Tone())
            assert not node.m_get_fault_state().m_is_tripped()
            assert node.m_get_fault_state().m_get_consecutive_failures() == 0
        except Exception:
            raise
        finally:
            pass

    def test_disabled_node_never_reaches_the_breaker(self) -> None:
        """Verify disabled node bypasses m_process_core and records no fault."""
        try:
            node = FailingNode()
            node.m_set_enabled(False)
            node.m_process(Dsp_Fault_Tone())
            assert node.m_calls == 0 and node.m_get_fault_state().m_get_total_failures() == 0
        except Exception:
            raise
        finally:
            pass
