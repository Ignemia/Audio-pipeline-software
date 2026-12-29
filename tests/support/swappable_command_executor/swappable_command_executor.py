"""INodeCommandExecutor whose target a test can change after the app was built."""

from collections.abc import Callable

from src.audio import INodeCommandExecutor
from src.audio.i_node_command_executor import CommandResult
from src.dsp_core import ServiceResult


class SwappableCommandExecutor(INodeCommandExecutor):
    """Hands every command to m_inner, which a test replaces with a fake."""

    def __init__(self, inner: INodeCommandExecutor) -> None:
        """Start with the executor of the app."""
        try:
            self.m_inner: INodeCommandExecutor = inner
        except Exception:
            raise
        finally:
            pass

    def m_execute(
        self, command: Callable[[], ServiceResult[CommandResult]], timeout_s: float | None = None
    ) -> ServiceResult[CommandResult]:
        """Delegate to the current target."""
        try:
            return self.m_inner.m_execute(command, timeout_s)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def m_is_attached(self) -> bool:
        """Ask the current target."""
        try:
            return self.m_inner.m_is_attached()
        except Exception:
            raise
        finally:
            pass
