"""Executor stub recording requested timeouts while always returning an error."""

from collections.abc import Callable

from src.audio import INodeCommandExecutor
from src.audio.i_node_command_executor import CommandResult
from src.dsp_core import ServiceResult, StatusCode
from tests.support.hydration_failure_test_constants import HydrationFailureTestConstants


class RecordingFailingExecutor(INodeCommandExecutor):
    """Executor stub that never runs the command and records every requested timeout."""

    def __init__(self) -> None:
        """Initialize recorded-timeouts log."""
        try:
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
        """Log timeout argument and fail with stub error without invoking ``command``."""
        try:
            _ = command
            self.m_timeouts.append(timeout_s)
            return ServiceResult.s_Err(
                HydrationFailureTestConstants.STUB_FAILURE, code=StatusCode.ERROR
            )
        except Exception:
            raise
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
