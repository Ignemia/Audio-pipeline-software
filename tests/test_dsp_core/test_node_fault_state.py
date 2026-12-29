"""Unit tests for NodeFaultState circuit breaker state transitions."""

import pytest

from src.dsp_core import NodeFaultConstants, NodeFaultState
from tests.support.fault_test_constants import FaultTestConstants


class TestNodeFaultState:
    """The breaker alone."""

    @pytest.mark.expects_node_faults
    def test_trips_at_limit_and_counts_totals(self) -> None:
        """Verify breaker trips exactly after failure limit is reached."""
        try:
            state = NodeFaultState(limit=3)
            exc = ValueError("x")
            assert state.m_record_failure(exc, 1) is False
            assert state.m_record_failure(exc, 1) is False
            assert state.m_record_failure(exc, 1) is True
            assert state.m_is_tripped() and state.m_get_total_failures() == 3
            assert not state.m_rearm_if_changed(1) and state.m_is_tripped()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_success_resets_the_consecutive_run(self) -> None:
        """Verify m_record_success clears consecutive failure count without clearing totals."""
        try:
            state = NodeFaultState(limit=3)
            state.m_record_failure(ValueError("x"), 1)
            state.m_record_failure(ValueError("x"), 1)
            state.m_record_success()
            assert state.m_get_consecutive_failures() == 0
            assert state.m_record_failure(ValueError("x"), 1) is False
            assert not state.m_is_tripped() and state.m_get_total_failures() == 3
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_param_version_change_rearms_half_open(self) -> None:
        """Verify bumping param_version triggers half-open trial execution."""
        try:
            state = NodeFaultState(limit=3)
            for _ in range(3):
                state.m_record_failure(ValueError("x"), 1)
            assert not state.m_rearm_if_changed(1) and state.m_is_tripped()
            assert state.m_rearm_if_changed(2) and not state.m_is_tripped()
            assert state.m_record_failure(ValueError("x"), 2) is True
            assert not state.m_rearm_if_changed(2) and state.m_is_tripped()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_error_text_is_one_bounded_line(self) -> None:
        """Verify captured error messages are single-line and bounded in length."""
        try:
            state = NodeFaultState()
            state.m_record_failure(RuntimeError(FaultTestConstants.ERROR_TEXT), 0)
            text = state.m_get_last_error()
            assert text.startswith("RuntimeError: boom second line")
            assert "\n" not in text and len(text) <= NodeFaultConstants.MAX_ERROR_TEXT_CHARS
            assert state.m_to_dict("n")[NodeFaultConstants.KEY_NODE_ID] == "n"
        except Exception:
            raise
        finally:
            pass
