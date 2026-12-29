"""Ownership-aware worker detach tests (KD-004 follow-up, M12 review finding 4)."""

import threading
import time
from unittest.mock import MagicMock

from src.audio import CommandExecutorConstants, PendingCommand, WorkerCommandExecutor
from src.dsp_core import ServiceResult
from tests.support.drain_thread import DrainThread
from tests.support.executor_test_constants import ExecutorTestConstants


class TestOwnershipAwareDetach:
    """A stale worker can never detach its successor (KD-004 follow-up, M12 review finding 4)."""

    def test_stale_worker_detach_is_a_no_op_and_the_new_worker_keeps_its_commands(self) -> None:
        """Verify detaching an old worker does not detach a newly attached successor."""
        try:
            executor = WorkerCommandExecutor()
            old = DrainThread(executor)
            old.m_start()
            old.m_halt()
            assert executor.m_detach_worker(old.m_get_thread()) is True
            new = DrainThread(executor)
            new.m_start()
            try:
                assert executor.m_detach_worker(old.m_get_thread()) is False
                assert executor.m_is_attached() is True
                assert executor.m_is_attached_worker(new.m_get_thread()) is True
                assert executor.m_is_attached_worker(old.m_get_thread()) is False
                res = executor.m_execute(
                    lambda: ServiceResult.s_Ok(threading.current_thread().name),
                    ExecutorTestConstants.LONG_TIMEOUT_S,
                )
                assert res.m_get_data() == ExecutorTestConstants.RESULT_THREAD_NAME
            finally:
                new.m_stop()
            assert executor.m_is_attached() is False
        except Exception:
            raise
        finally:
            pass

    def test_stale_detach_does_not_drain_commands_queued_for_the_new_worker(self) -> None:
        """Verify stale worker detach leaves queued commands for successor intact."""
        try:
            executor = WorkerCommandExecutor()
            old = DrainThread(executor)
            old.m_start()
            old.m_halt()
            executor.m_detach_worker(old.m_get_thread())
            new = DrainThread(executor, drain=False)
            new.m_start()
            names: list[str] = []
            outcome: list[ServiceResult[bool]] = []

            def command() -> ServiceResult[bool]:
                """Record executing thread name."""
                try:
                    names.append(threading.current_thread().name)
                    return ServiceResult.s_Ok(True)
                except Exception:
                    raise
                finally:
                    pass

            def submit() -> bool:
                """Submit command from background thread and record result."""
                try:
                    outcome.append(
                        executor.m_execute(command, ExecutorTestConstants.LONG_TIMEOUT_S)
                    )
                    return True
                except Exception:
                    raise
                finally:
                    pass

            submitter = threading.Thread(target=submit)
            try:
                submitter.start()
                deadline = time.monotonic() + ExecutorTestConstants.JOIN_S
                while executor.m_get_queue().qsize() == 0 and time.monotonic() < deadline:
                    time.sleep(ExecutorTestConstants.POLL_S)
                assert executor.m_get_queue().qsize() == 1
                assert executor.m_detach_worker(old.m_get_thread()) is False
                assert executor.m_get_queue().qsize() == 1
                assert names == []
                assert executor.m_is_attached() is True
            finally:
                new.m_stop()
                submitter.join(timeout=ExecutorTestConstants.JOIN_S)
            assert len(outcome) == 1 and outcome[0].m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_detaching_a_running_worker_from_another_thread_fails_queued_commands(self) -> None:
        """Verify external detach rejects unstarted queued commands with MSG_DETACHED."""
        try:
            executor = WorkerCommandExecutor()
            worker = DrainThread(executor, drain=False)
            worker.m_start()
            ran: list[bool] = []
            outcome: list[ServiceResult[bool]] = []

            def submit() -> bool:
                """Submit command that should be rejected by external detach."""
                try:
                    outcome.append(
                        executor.m_execute(
                            lambda: ServiceResult.s_Ok(ran.append(True) is None),
                            ExecutorTestConstants.LONG_TIMEOUT_S,
                        )
                    )
                    return True
                except Exception:
                    raise
                finally:
                    pass

            submitter = threading.Thread(target=submit)
            try:
                submitter.start()
                deadline = time.monotonic() + ExecutorTestConstants.JOIN_S
                while executor.m_get_queue().qsize() == 0 and time.monotonic() < deadline:
                    time.sleep(ExecutorTestConstants.POLL_S)
                assert worker.m_is_alive()
                assert executor.m_detach_worker(worker.m_get_thread()) is True
                submitter.join(timeout=ExecutorTestConstants.JOIN_S)
            finally:
                worker.m_stop()
            assert ran == []
            assert len(outcome) == 1 and outcome[0].m_is_err()
            assert outcome[0].m_get_message() == CommandExecutorConstants.MSG_DETACHED
            assert executor.m_is_attached() is False
        except Exception:
            raise
        finally:
            pass

    def test_detaching_from_the_worker_thread_itself_drains_inline(self) -> None:
        """Verify detaching on the worker thread itself executes pending commands inline."""
        try:
            executor = WorkerCommandExecutor()
            names: list[str] = []
            results: list[bool] = []

            def run_as_worker() -> bool:
                """Attach current thread as worker, enqueue command, and self-detach."""
                try:
                    me = threading.current_thread()
                    executor.m_attach_worker(me)
                    pending: PendingCommand[bool] = PendingCommand(
                        lambda: ServiceResult.s_Ok(
                            names.append(threading.current_thread().name) is None
                        )
                    )
                    executor.m_get_queue().put(pending)
                    results.append(executor.m_detach_worker(me))
                    results.append(pending.m_get_result().m_is_ok())
                    return True
                except Exception:
                    raise
                finally:
                    pass

            thread = threading.Thread(
                target=run_as_worker, name=ExecutorTestConstants.RESULT_THREAD_NAME
            )
            thread.start()
            thread.join(timeout=ExecutorTestConstants.JOIN_S)
            assert results == [True, True]
            assert names == [ExecutorTestConstants.RESULT_THREAD_NAME]
            assert executor.m_is_attached() is False
        except Exception:
            raise
        finally:
            pass

    def test_detach_without_any_attached_worker_returns_false(self) -> None:
        """Verify detaching when no worker is attached returns False."""
        try:
            executor = WorkerCommandExecutor()
            assert executor.m_detach_worker(threading.current_thread()) is False
            assert executor.m_is_attached() is False
        except Exception:
            raise
        finally:
            pass

    def test_posted_command_runs_inline_or_when_the_worker_detaches(self) -> None:
        """Verify m_post never waits: idle runs at once, a busy worker runs it on its way out."""
        try:
            ran: list[str] = []

            def record() -> ServiceResult[bool]:
                """Record the thread that ran the command."""
                ran.append(threading.current_thread().name)
                return ServiceResult.s_Ok(True)

            executor = WorkerCommandExecutor()
            assert executor.m_post(record) is True
            assert ran == [threading.current_thread().name]

            release = threading.Event()

            def busy() -> bool:
                """Hold the worker, then detach it as the DSP loop does."""
                release.wait(ExecutorTestConstants.LONG_TIMEOUT_S)
                return executor.m_detach_worker(threading.current_thread())

            worker = threading.Thread(target=busy, name=ExecutorTestConstants.RESULT_THREAD_NAME)
            executor.m_attach_worker(worker)
            worker.start()
            assert executor.m_post(record) is True
            assert len(ran) == 1
            release.set()
            worker.join(ExecutorTestConstants.LONG_TIMEOUT_S)
            assert ran[1:] == [ExecutorTestConstants.RESULT_THREAD_NAME]
        except Exception:
            raise
        finally:
            pass

    def test_timed_out_command_never_runs_beside_a_new_worker(self) -> None:
        """KD-033: a worker that attached while the caller waited for the lock owns the state."""
        try:
            executor = WorkerCommandExecutor()
            ran: list[bool] = []
            results: list[ServiceResult[bool]] = []

            def command() -> ServiceResult[bool]:
                """Record that the command ran."""
                ran.append(True)
                return ServiceResult.s_Ok(True)

            caller = threading.Thread(
                target=lambda: results.append(executor.m_resolve_timeout(PendingCommand(command)))
            )
            new_worker = threading.Thread(target=lambda: None)
            queued = threading.Event()
            lock = vars(executor)["_WorkerCommandExecutor__m_inline_lock"]
            watched = MagicMock()

            def enter() -> bool:
                """Report that the caller has reached the inline lock, then take it."""
                if threading.current_thread() is caller:
                    queued.set()
                return lock.acquire()

            watched.__enter__.side_effect = enter
            watched.__exit__.side_effect = lambda *_: lock.release()
            vars(executor)["_WorkerCommandExecutor__m_inline_lock"] = watched

            def restart() -> bool:
                """Let the caller queue for the inline lock, then attach the next worker."""
                caller.start()
                assert queued.wait(ExecutorTestConstants.JOIN_S)
                return executor.m_attach_worker(new_worker)

            assert executor.m_run_exclusive(restart)
            caller.join(ExecutorTestConstants.LONG_TIMEOUT_S)
            assert ran == []
            assert len(results) == 1 and results[0].m_is_err()
        except Exception:
            raise
        finally:
            pass
