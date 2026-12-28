"""Inline INodeCommandExecutor that counts the commands routed through it."""

from collections.abc import Callable

from src.audio import INodeCommandExecutor
from src.audio.i_node_command_executor import CommandResult
from src.dsp_core import ServiceResult


class SpyNodeCommandExecutor(INodeCommandExecutor):
    """Runs every command immediately on the calling thread and records the call count."""

    def __init__(self) -> None:
        """Start with no recorded commands."""
        try:
            self.m_calls: int = 0
        except Exception:
            raise
        finally:
            pass

    def m_execute(
        self, command: Callable[[], ServiceResult[CommandResult]], timeout_s: float | None = None
    ) -> ServiceResult[CommandResult]:
        """Count and run the command; the timeout is irrelevant for an inline executor."""
        try:
            _ = timeout_s
            self.m_calls += 1
            return command()
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def m_is_attached(self) -> bool:
        """No DSP worker: this stub never routes commands."""
        try:
            return False
        except Exception:
            raise
        finally:
            pass
