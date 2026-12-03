"""Executor that runs commands immediately on the calling thread (engine stopped, tests)."""

from collections.abc import Callable

from src.audio.command_executor import INodeCommandExecutor, T
from src.audio.pending_command import PendingCommand
from src.dsp_core import ServiceResult


class InlineCommandExecutor(INodeCommandExecutor):
    """Runs the command in place; safe whenever no DSP worker is processing audio."""

    def execute(
        self,
        command: Callable[[], ServiceResult[T]],
        timeout_s: float | None = None,
    ) -> ServiceResult[T]:
        """Run command on the caller's thread, converting exceptions into error results."""
        _ = timeout_s
        pending: PendingCommand[T] = PendingCommand(command)
        pending.try_claim()
        pending.run_claimed()
        return pending.get_result()
