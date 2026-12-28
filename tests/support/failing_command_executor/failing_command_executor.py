"""INodeCommandExecutor stub that counts calls and always fails with timeout."""

from collections.abc import Callable

from src.audio import CommandExecutorConstants, INodeCommandExecutor
from src.audio.i_node_command_executor import CommandResult
from src.dsp_core import ServiceResult, StatusCode


class FailingCommandExecutor(INodeCommandExecutor):
    """Stand-in for a DSP worker that is too busy: never runs the command, reports timeout."""

    def __init__(self) -> None:
        """Initialize call counter."""
        try:
            self.m_calls: int = 0
        except Exception:
            raise
        finally:
            pass

    def m_execute(
        self,
        command: Callable[[], ServiceResult[CommandResult]],
        timeout_s: float | None = None,
    ) -> ServiceResult[CommandResult]:
        """Increment call count and return timeout error without executing ``command``."""
        try:
            _ = (command, timeout_s)
            self.m_calls += 1
            return ServiceResult.s_Err(
                CommandExecutorConstants.MSG_TIMEOUT, code=StatusCode.ERROR
            )
        except Exception:
            raise
        finally:
            pass

    def m_is_attached(self) -> bool:
        """A worker owns the state: this stub stands for a busy one."""
        try:
            return True
        except Exception:
            raise
        finally:
            pass
