"""Executor that hands commands to the DSP worker thread, which applies them between blocks."""

import queue
import threading
from collections.abc import Callable
from typing import Any

from src.audio.command_executor import INodeCommandExecutor, T
from src.audio.command_executor_constants import CommandExecutorConstants
from src.audio.pending_command import PendingCommand
from src.dsp_core import ServiceResult, StatusCode


class WorkerCommandExecutor(INodeCommandExecutor):
    """Single-writer command path: submitters enqueue and wait, the worker drains lock-free.

    The worker never blocks on this class: ``drain`` uses ``get_nowait`` and a non-blocking claim
    token. Submitters wait on an event with a timeout. While no worker is attached, or when called
    from the worker itself, commands run inline.
    """

    def __init__(
        self,
        default_timeout_s: float = CommandExecutorConstants.DEFAULT_TIMEOUT_S,
    ) -> None:
        self._queue: queue.SimpleQueue[PendingCommand[Any]] = queue.SimpleQueue()
        self._worker: threading.Thread | None = None
        self._active: bool = False
        self._default_timeout_s: float = default_timeout_s

    def attach_worker(self, worker: threading.Thread) -> bool:
        """Route commands to worker; call before the worker thread starts."""
        self._worker = worker
        self._active = True
        return True

    def detach_worker(self) -> bool:
        """Stop queueing, then run anything still queued so no submitter is left waiting."""
        self._active = False
        self.drain()
        self._worker = None
        return True

    def is_attached(self) -> bool:
        """Return True while commands are being routed to a DSP worker thread."""
        return self._active

    def drain(self) -> int:
        """Run every queued command that has not been cancelled; returns how many ran."""
        executed = 0
        while True:
            try:
                pending = self._queue.get_nowait()
            except queue.Empty:
                return executed
            if pending.try_claim():
                pending.run_claimed()
                executed += 1

    def execute(
        self,
        command: Callable[[], ServiceResult[T]],
        timeout_s: float | None = None,
    ) -> ServiceResult[T]:
        """Queue command for the worker and wait; run inline when no worker owns DSP state."""
        pending: PendingCommand[T] = PendingCommand(command)
        if not self._active or threading.current_thread() is self._worker:
            pending.try_claim()
            pending.run_claimed()
            return pending.get_result()

        self._queue.put(pending)
        limit = self._default_timeout_s if timeout_s is None else timeout_s
        if pending.wait(limit):
            return pending.get_result()
        return self._resolve_timeout(pending)

    def _resolve_timeout(self, pending: PendingCommand[T]) -> ServiceResult[T]:
        """Cancel an unstarted command, or wait for one the worker already began."""
        if pending.try_claim():
            if not self._active:
                pending.run_claimed()
                return pending.get_result()
            return ServiceResult.err(
                CommandExecutorConstants.MSG_TIMEOUT,
                code=StatusCode.ERROR,
            )
        if pending.wait(CommandExecutorConstants.CLAIMED_GRACE_S):
            return pending.get_result()
        return ServiceResult.err(
            CommandExecutorConstants.MSG_STILL_RUNNING,
            code=StatusCode.ERROR,
        )
