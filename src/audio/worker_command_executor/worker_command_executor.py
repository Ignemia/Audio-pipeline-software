"""Executor that hands commands to the DSP worker thread between audio blocks."""

import queue
import threading
from collections.abc import Callable
from typing import Any

from src.audio.command_executor_constants import CommandExecutorConstants
from src.audio.i_node_command_executor import CommandResult, INodeCommandExecutor
from src.audio.pending_command import PendingCommand
from src.dsp_core import ServiceResult, StatusCode


class WorkerCommandExecutor(INodeCommandExecutor):
    """Single-writer command path: submitters enqueue and wait, worker drains lock-free.

    With no worker attached, commands run inline under one re-entrant inline lock, which
    the engine lifecycle also takes (m_run_exclusive, m_attach_worker, detach drain), so
    node state has exactly one writer in every engine state. Lock order: engine
    lifecycle lock -> inline lock; commands must never take the engine lifecycle lock.
    """

    def __init__(
        self,
        default_timeout_s: float = CommandExecutorConstants.DEFAULT_TIMEOUT_S,
    ) -> None:
        """Initialize lock-free command queue and thread ownership lock."""
        try:
            self.__m_queue: queue.SimpleQueue[PendingCommand[Any]] = queue.SimpleQueue()
            self.__m_worker: threading.Thread | None = None
            self.__m_active: bool = False
            self.__m_ownership_lock: threading.Lock = threading.Lock()
            self.__m_inline_lock: threading.RLock = threading.RLock()
            self.__m_default_timeout_s: float = default_timeout_s
        except Exception as exc:
            raise RuntimeError(f"Failed initializing WorkerCommandExecutor: {exc}") from exc
        finally:
            pass

    def m_get_queue(self) -> queue.SimpleQueue[PendingCommand[Any]]:
        """Return the queue of the commands that wait for the next drain."""
        try:
            return self.__m_queue
        except Exception as exc:
            raise RuntimeError(f"Command queue unavailable: {exc}") from exc
        finally:
            pass

    def m_attach_worker(self, worker: threading.Thread) -> bool:
        """Route commands to worker; waits for in-flight inline commands. Call before start."""
        try:
            with self.__m_inline_lock, self.__m_ownership_lock:
                self.__m_worker = worker
                self.__m_active = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_detach_worker(self, worker: threading.Thread) -> bool:
        """Detach worker if it still owns executor; stale worker returns False."""
        try:
            with self.__m_ownership_lock:
                if worker is not self.__m_worker:
                    return False
                self.__m_active = False
                self.__m_worker = None
            if worker is threading.current_thread() or not worker.is_alive():
                with self.__m_inline_lock:
                    # A new worker may have attached while we waited: the queue is its now.
                    if not self.__m_active:
                        self.m_drain()
            else:
                self.__m_cancel_queued()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_attached_worker(self, worker: threading.Thread) -> bool:
        """Return True while worker is the thread that currently owns DSP state."""
        try:
            return self.__m_active and worker is self.__m_worker
        except Exception:
            return False
        finally:
            pass

    def m_is_attached(self) -> bool:
        """Return True while commands are being routed to a DSP worker thread."""
        try:
            return self.__m_active
        except Exception:
            return False
        finally:
            pass

    def m_drain(self) -> int:
        """Run every queued command not cancelled; returns count executed."""
        executed = 0
        try:
            while not self.__m_queue.empty():  # idle worker passes must not raise an exception
                try:
                    pending = self.__m_queue.get_nowait()
                except queue.Empty:
                    return executed
                if pending.m_try_claim():
                    pending.m_run_claimed()
                    executed += 1
            return executed
        except Exception:
            return executed
        finally:
            pass

    def __m_cancel_queued(self) -> int:
        """Fail every unclaimed queued command during unjoined detach."""
        cancelled = 0
        try:
            while True:
                try:
                    pending = self.__m_queue.get_nowait()
                except queue.Empty:
                    return cancelled
                if pending.m_try_claim():
                    pending.m_fail_claimed(CommandExecutorConstants.MSG_DETACHED)
                    cancelled += 1
        except Exception:
            return cancelled
        finally:
            pass

    def m_execute(
        self,
        command: Callable[[], ServiceResult[CommandResult]],
        timeout_s: float | None = None,
    ) -> ServiceResult[CommandResult]:
        """Queue command for worker and wait; run inline when no worker owns state."""
        try:
            pending: PendingCommand[CommandResult] = PendingCommand(command)
            if self.__m_active and threading.current_thread() is self.__m_worker:
                return pending.m_run_now()
            if not self.__m_active:
                with self.__m_inline_lock:
                    if not self.__m_active:
                        return pending.m_run_now()

            self.__m_queue.put(pending)
            limit = self.__m_default_timeout_s if timeout_s is None else timeout_s
            if pending.m_wait(limit):
                return pending.m_get_result()
            return self.m_resolve_timeout(pending)
        except Exception as exc:
            return ServiceResult.s_Err(f"Command execution failed: {exc}", code=StatusCode.ERROR)
        finally:
            pass

    def m_post(self, command: Callable[[], ServiceResult[CommandResult]]) -> bool:
        """Queue command without waiting; the worker runs it, at the latest when it detaches."""
        try:
            self.__m_queue.put(PendingCommand(command))
            if not self.__m_active:
                with self.__m_inline_lock:
                    if not self.__m_active:
                        self.m_drain()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_resolve_timeout(
        self, pending: PendingCommand[CommandResult]
    ) -> ServiceResult[CommandResult]:
        """Cancel an unstarted command or wait briefly for a running one."""
        try:
            if pending.m_try_claim():
                if not self.__m_active:
                    with self.__m_inline_lock:
                        if not self.__m_active:  # a new worker may have attached (KD-033)
                            pending.m_run_claimed()
                            return pending.m_get_result()
                return ServiceResult.s_Err(
                    CommandExecutorConstants.MSG_TIMEOUT,
                    code=StatusCode.ERROR,
                )
            if pending.m_wait(CommandExecutorConstants.CLAIMED_GRACE_S):
                return pending.m_get_result()
            return ServiceResult.s_Err(
                CommandExecutorConstants.MSG_STILL_RUNNING,
                code=StatusCode.ERROR,
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Command timeout resolution failed: {exc}")
        finally:
            pass

    def m_run_exclusive(self, command: Callable[[], CommandResult]) -> CommandResult:
        """Run a lifecycle mutation (no worker attached) serialized with inline commands."""
        try:
            with self.__m_inline_lock:
                return command()
        except Exception as exc:
            raise RuntimeError(f"Exclusive lifecycle command failed: {exc}") from exc
        finally:
            pass
