"""Unit tests for PendingCommand claim-token mutual exclusion."""

from src.audio import CommandExecutorConstants, PendingCommand
from src.dsp_core import ServiceResult
from tests.support.executor_test_constants import ExecutorTestConstants


class TestPendingCommand:
    """The claim token lets exactly one side own a command without ever blocking."""

    def test_only_the_first_claim_wins(self) -> None:
        """Verify m_try_claim grants ownership at most once."""
        try:
            pending: PendingCommand[str] = PendingCommand(
                lambda: ServiceResult.s_Ok(ExecutorTestConstants.RESULT_OK)
            )
            assert pending.m_try_claim() is True
            assert pending.m_try_claim() is False
        except Exception:
            raise
        finally:
            pass

    def test_unrun_command_reports_no_result(self) -> None:
        """Verify unexecuted PendingCommand reports MSG_NO_RESULT."""
        try:
            pending: PendingCommand[str] = PendingCommand(
                lambda: ServiceResult.s_Ok(ExecutorTestConstants.RESULT_OK)
            )
            res = pending.m_get_result()
            assert res.m_is_err() and res.m_get_message() == CommandExecutorConstants.MSG_NO_RESULT
        except Exception:
            raise
        finally:
            pass
