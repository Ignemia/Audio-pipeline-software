"""INodeCommandExecutor spy that counts the commands routed through it."""

from collections.abc import Callable

from src.audio import INodeCommandExecutor
from src.audio.i_node_command_executor import CommandResult
from src.dsp_core import ServiceResult


class SpyNodeCommandExecutor(INodeCommandExecutor):
    """Records calls and timeouts; runs on the calling thread, or through a wrapped executor."""

    def __init__(self, inner: INodeCommandExecutor | None = None) -> None:
        """Start with no recorded commands."""
        try:
            self.__m_inner: INodeCommandExecutor | None = inner
            self.m_calls: int = 0
            self.m_timeouts: list[float | None] = []
        except Exception:
            raise
        finally:
            pass

    def m_execute(
        self, command: Callable[[], ServiceResult[CommandResult]], timeout_s: float | None = None
    ) -> ServiceResult[CommandResult]:
        """Record the call, then delegate to the wrapped executor or run the command."""
        try:
            self.m_calls += 1
            self.m_timeouts.append(timeout_s)
            if self.__m_inner is not None:
                return self.__m_inner.m_execute(command, timeout_s)
            return command()
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def m_is_attached(self) -> bool:
        """Ask the wrapped executor; without one there is no DSP worker."""
        try:
            return self.__m_inner is not None and self.__m_inner.m_is_attached()
        except Exception:
            raise
        finally:
            pass
