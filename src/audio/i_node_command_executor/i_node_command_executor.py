"""Contract for running node-mutating control commands on the thread owning DSP state."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import TypeVar

from src.dsp_core import ServiceResult

CommandResult = TypeVar("CommandResult")


class INodeCommandExecutor(ABC):
    """Runs a control command so live DSP state is only ever mutated by its owning thread."""

    @abstractmethod
    def m_execute(
        self,
        command: Callable[[], ServiceResult[CommandResult]],
        timeout_s: float | None = None,
    ) -> ServiceResult[CommandResult]:
        """Run command and return its own result, or an error result on timeout or exception."""
        try:
            _ = (command, timeout_s)
            return ServiceResult.s_Err("Not implemented")
        except Exception:
            return ServiceResult.s_Err("Not implemented")
        finally:
            pass

    @abstractmethod
    def m_is_attached(self) -> bool:
        """Return True while commands are being routed to a DSP worker thread."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass
