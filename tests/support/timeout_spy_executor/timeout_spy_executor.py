"""Delegating INodeCommandExecutor spy recording requested timeouts."""

from collections.abc import Callable

from src.audio import INodeCommandExecutor, T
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
        command: Callable[[], ServiceResult[T]],
        timeout_s: float | None = None,
    ) -> ServiceResult[T]:
        """Record timeout and delegate to inner executor."""
        try:
            self.m_timeouts.append(timeout_s)
            return self.__m_inner.m_execute(command, timeout_s)
        except Exception:
            raise
        finally:
            pass
