"""Command executor that is too busy for chosen commands and runs the others."""

from collections.abc import Callable, Container

from src.audio import CommandExecutorConstants, INodeCommandExecutor
from src.audio.i_node_command_executor import CommandResult
from src.dsp_core import ServiceResult, StatusCode


class ScriptedCommandExecutor(INodeCommandExecutor):
    """Stand-in for a DSP worker that is busy for a moment."""

    def __init__(self, inner: INodeCommandExecutor, refused_calls: Container[int]) -> None:
        """inner runs a command unless its number, counted from 0, is in refused_calls."""
        try:
            self.__m_inner: INodeCommandExecutor = inner
            self.__m_refused_calls: Container[int] = refused_calls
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
        """Answer with the timeout error, or run the command."""
        try:
            number = self.m_calls
            self.m_calls += 1
            if number in self.__m_refused_calls:
                return ServiceResult.s_Err(
                    CommandExecutorConstants.MSG_TIMEOUT, code=StatusCode.ERROR
                )
            return self.__m_inner.m_execute(command, timeout_s)
        except Exception:
            raise
        finally:
            pass

    def m_is_attached(self) -> bool:
        """Answer as the inner one."""
        try:
            return self.__m_inner.m_is_attached()
        except Exception:
            raise
        finally:
            pass
