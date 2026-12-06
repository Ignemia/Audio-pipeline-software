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
        self._ownership_lock: threading.Lock = threading.Lock()
        self._default_timeout_s: float = default_timeout_s

    def attach_worker(self, worker: threading.Thread) -> bool:
        """Route commands to worker; call before the worker thread starts."""
        with self._ownership_lock:
            self._worker = worker
            self._active = True
        return True

    def detach_worker(self, worker: threading.Thread) -> bool:
        """Detach worker if it still owns the executor; a stale worker is a no-op returning False.

        Ownership is compared by thread identity, so an old worker that outlives a stop/restart
        cannot detach its successor (epoch guard). Queued commands are then run only when no other
        thread can still be mutating DSP state: by the worker itself, or after it has exited. When
        another thread detaches a worker that is still running (join timeout), queued commands are
        failed instead of run, so no submitter keeps waiting and no two threads touch the nodes.
        """
        with self._ownership_lock:
            if worker is not self._worker:
                return False
            self._active = False
            self._worker = None
        if worker is threading.current_thread() or not worker.is_alive():
            self.drain()
        else:
            self._cancel_queued()
        return True

    def is_attached_worker(self, worker: threading.Thread) -> bool:
        """Return True while worker is the thread that currently owns DSP state."""
        return self._active and worker is self._worker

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

    def _cancel_queued(self) -> int:
        """Fail every queued command that has not been claimed; returns how many were failed."""
        cancelled = 0
        while True:
            try:
                pending = self._queue.get_nowait()
            except queue.Empty:
                return cancelled
            if pending.try_claim():
                pending.fail_claimed(CommandExecutorConstants.MSG_DETACHED)
                cancelled += 1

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
            return ServiceResult.s_Err(
                CommandExecutorConstants.MSG_TIMEOUT,
                code=StatusCode.ERROR,
            )
        if pending.wait(CommandExecutorConstants.CLAIMED_GRACE_S):
            return pending.get_result()
        return ServiceResult.s_Err(
            CommandExecutorConstants.MSG_STILL_RUNNING,
            code=StatusCode.ERROR,
        )
