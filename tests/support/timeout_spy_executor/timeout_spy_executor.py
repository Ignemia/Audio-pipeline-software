"""Delegating INodeCommandExecutor spy recording requested timeouts."""

from collections.abc import Callable

from src.audio import INodeCommandExecutor
from src.audio.i_node_command_executor import CommandResult
from src.dsp_core import ServiceResult


class TimeoutSpyExecutor(INodeCommandExecutor):
    """Delegates to a real executor while recording every requested timeout."""

    def __init__(self, inner: INodeCommandExecutor) -> None:
        """Wrap inner executor and initialize timeout log."""
        try:
            self.__m_inner: INodeCommandExecutor = inner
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
        """Record timeout and delegate to inner executor."""
        try:
            self.m_timeouts.append(timeout_s)
            return self.__m_inner.m_execute(command, timeout_s)
        except Exception:
            raise
        finally:
            pass

    def m_is_attached(self) -> bool:
        """Ask the wrapped executor."""
        try:
            return self.__m_inner.m_is_attached()
        except Exception:
            raise
        finally:
            pass
