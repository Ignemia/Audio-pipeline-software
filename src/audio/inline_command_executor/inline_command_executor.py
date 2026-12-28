"""Executor that runs commands immediately on the calling thread."""

from collections.abc import Callable

from src.audio.i_node_command_executor import CommandResult, INodeCommandExecutor
from src.audio.pending_command import PendingCommand
from src.dsp_core import ServiceResult


class InlineCommandExecutor(INodeCommandExecutor):
    """Runs the command in place; safe whenever no DSP worker is processing audio."""

    def m_execute(
        self,
        command: Callable[[], ServiceResult[CommandResult]],
        timeout_s: float | None = None,
    ) -> ServiceResult[CommandResult]:
        """Run command on the caller's thread, converting exceptions into error results."""
        try:
            _ = timeout_s
            pending: PendingCommand[CommandResult] = PendingCommand(command)
            pending.m_try_claim()
            pending.m_run_claimed()
            return pending.m_get_result()
        except Exception as exc:
            return ServiceResult.s_Err(f"Inline execute failed: {exc}")
        finally:
            pass
