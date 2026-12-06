"""One queued control command with a non-blocking one-shot claim token and a result slot."""

import threading
from collections.abc import Callable
from typing import Generic, TypeVar

from src.audio.command_executor_constants import CommandExecutorConstants
from src.dsp_core import ServiceResult, StatusCode

T = TypeVar("T")


class PendingCommand(Generic[T]):
    """A command that exactly one thread may claim and run; the other side never blocks on it.

    The claim token is a lock acquired with ``blocking=False`` and never released, so whichever
    of the worker (execute) or the submitter (cancel after timeout) claims first owns the command.
    """

    def __init__(self, command: Callable[[], ServiceResult[T]]) -> None:
        self._command: Callable[[], ServiceResult[T]] = command
        self._claim: threading.Lock = threading.Lock()
        self._done: threading.Event = threading.Event()
        self._result: ServiceResult[T] | None = None

    def try_claim(self) -> bool:
        """Atomically claim the command without blocking; True if the caller now owns it."""
        return self._claim.acquire(blocking=False)

    def run_claimed(self) -> bool:
        """Execute the command (caller must own the claim) and publish its result."""
        try:
            self._result = self._command()
        except Exception as exc:
            self._result = ServiceResult.s_Err(
                f"{CommandExecutorConstants.MSG_COMMAND_FAILED}: {exc}",
                code=StatusCode.ERROR,
            )
        finally:
            self._done.set()
        return True

    def fail_claimed(self, message: str) -> bool:
        """Publish an error result without running the command (caller must own the claim)."""
        self._result = ServiceResult.s_Err(message, code=StatusCode.ERROR)
        self._done.set()
        return True

    def wait(self, timeout_s: float) -> bool:
        """Block the submitting thread until the command finished or the timeout elapsed."""
        return self._done.wait(timeout_s)

    def get_result(self) -> ServiceResult[T]:
        """Return the published result, or an error if the command produced none."""
        if self._result is None:
            return ServiceResult.s_Err(
                CommandExecutorConstants.MSG_NO_RESULT,
                code=StatusCode.ERROR,
            )
        return self._result
