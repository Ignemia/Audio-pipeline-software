"""One queued control command with a non-blocking one-shot claim token and a result slot."""

import threading
from collections.abc import Callable
from typing import Generic, TypeVar

from src.audio.command_executor_constants import CommandExecutorConstants
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode

CommandResult = TypeVar("CommandResult")


class PendingCommand(Generic[CommandResult]):
    """A command that exactly one thread may claim and run cleanly without blocking."""

    def __init__(self, command: Callable[[], ServiceResult[CommandResult]]) -> None:
        """Bind command callback and initialize atomic claim/completion primitives."""
        try:
            self.__m_command: Callable[[], ServiceResult[CommandResult]] = command
            self.__m_claim: threading.Lock = threading.Lock()
            self.__m_done: threading.Event = threading.Event()
            self.__m_result: ServiceResult[CommandResult] | None = None
            self.__m_error: Exception | None = None  # logged by the thread that waits
        except Exception as exc:
            raise RuntimeError(f"Failed initializing PendingCommand: {exc}") from exc
        finally:
            pass

    def m_try_claim(self) -> bool:
        """Atomically claim the command without blocking; True if caller owns it."""
        try:
            return self.__m_claim.acquire(blocking=False)
        except Exception:
            return False
        finally:
            pass

    def m_run_claimed(self) -> bool:
        """Execute the command (caller owns claim) and publish its typed ServiceResult."""
        try:
            self.__m_result = self.__m_command()
            return True
        except Exception as exc:
            self.__m_error = exc
            self.__m_result = ServiceResult.s_Err(
                CommandExecutorConstants.MSG_COMMAND_FAILED, code=StatusCode.ERROR
            )
            return False
        finally:
            self.__m_done.set()

    def m_run_now(self) -> ServiceResult[CommandResult]:
        """Claim and run a command that was never queued, on the calling thread."""
        try:
            if self.m_try_claim():
                self.m_run_claimed()
            return self.m_get_result()
        except Exception as exc:
            return ServiceResult.s_Err(f"PendingCommand failed: {exc}", code=StatusCode.ERROR)
        finally:
            pass

    def m_fail_claimed(self, message: str) -> bool:
        """Publish an error result without running the command (caller owns claim)."""
        try:
            self.__m_result = ServiceResult.s_Err(message, code=StatusCode.ERROR)
            return True
        except Exception:
            return False
        finally:
            self.__m_done.set()

    def m_wait(self, timeout_s: float) -> bool:
        """Block the submitting thread until command completion or timeout."""
        try:
            return self.__m_done.wait(timeout_s)
        except Exception:
            return False
        finally:
            pass

    def m_get_result(self) -> ServiceResult[CommandResult]:
        """Return published result, or an error; an exception of the command is logged here."""
        try:
            error, self.__m_error = self.__m_error, None
            if error is not None:
                return LoggedFailure.s_Answer(
                    CommandExecutorConstants.MSG_COMMAND_FAILED, error, RuntimeEventCategory.ENGINE
                )
            if self.__m_result is None:
                return ServiceResult.s_Err(
                    CommandExecutorConstants.MSG_NO_RESULT,
                    code=StatusCode.ERROR,
                )
            return self.__m_result
        except Exception as exc:
            return ServiceResult.s_Err(f"PendingCommand failed: {exc}", code=StatusCode.ERROR)
        finally:
            pass
