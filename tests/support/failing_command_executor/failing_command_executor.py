"""INodeCommandExecutor stub that counts calls and always fails with timeout."""

from collections.abc import Callable

from src.audio import CommandExecutorConstants, INodeCommandExecutor, T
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
        command: Callable[[], ServiceResult[T]],
        timeout_s: float | None = None,
    ) -> ServiceResult[T]:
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
