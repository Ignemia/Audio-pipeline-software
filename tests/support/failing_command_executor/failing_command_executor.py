"""INodeCommandExecutor stub that never runs a command and always fails."""

from collections.abc import Callable

from src.audio import CommandExecutorConstants, INodeCommandExecutor
from src.audio.i_node_command_executor import CommandResult
from src.dsp_core import ServiceResult, StatusCode


class FailingCommandExecutor(INodeCommandExecutor):
    """Stand-in for a DSP worker that is too busy, or for any refusal of a command."""

    def __init__(
        self, message: str = CommandExecutorConstants.MSG_TIMEOUT, attached: bool = True
    ) -> None:
        """message is the error to report; attached says whether a worker owns the state."""
        try:
            self.__m_message: str = message
            self.__m_attached: bool = attached
            self.m_calls: int = 0
            self.m_timeouts: list[float | None] = []
        except Exception:
            raise
        finally:
            pass

    def m_execute(
        self,
        command: Callable[[], ServiceResult[CommandResult]],
        timeout_s: float | None = None,
    ) -> ServiceResult[CommandResult]:
        """Record the call and its timeout, then fail without running ``command``."""
        try:
            _ = command
            self.m_calls += 1
            self.m_timeouts.append(timeout_s)
            return ServiceResult.s_Err(self.__m_message, code=StatusCode.ERROR)
        except Exception:
            raise
        finally:
            pass

    def m_is_attached(self) -> bool:
        """Answer as configured."""
        try:
            return self.__m_attached
        except Exception:
            raise
        finally:
            pass
