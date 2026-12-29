"""WorkerCommandExecutor queue, claim, timeout, cancel, and detach tests."""

import queue
import threading
import time
from collections.abc import Callable
from typing import Any
from unittest.mock import MagicMock, patch

from src.audio import CommandExecutorConstants, PendingCommand, WorkerCommandExecutor
from src.dsp_core import ServiceResult, StatusCode
from tests.support.drain_thread import DrainThread
from tests.support.executor_test_constants import ExecutorTestConstants


class TestWorkerCommandExecutor:
    """Queue, claim, timeout, cancel, drain-on-detach, and re-entrancy behavior."""

    @staticmethod
    def s_CountTimeoutsFrom(
        started: threading.Event, grace: threading.Event, waits: list[float]
    ) -> Callable[[PendingCommand[Any], float], bool]:
        """Return an m_wait whose timeouts count only once the worker runs the command.

        Each timeout is recorded in waits; grace is set when the second wait, the one for a
        running command, begins.
        """
        try:
            original = PendingCommand.m_wait

            def Wait(pending: PendingCommand[Any], timeout_s: float) -> bool:
                """Wait for the start of the command, then for its end."""
                try:
                    started.wait(ExecutorTestConstants.JOIN_S)
                    waits.append(timeout_s)
                    if len(waits) > 1:
                        grace.set()
                    return original(pending, timeout_s)
                except Exception:
                    raise
                finally:
                    pass

            return Wait
        except Exception:
            raise
        finally:
            pass

    def test_unattached_executor_runs_inline(self) -> None:
        """Verify unattached WorkerCommandExecutor executes commands inline."""
        try:
            executor = WorkerCommandExecutor()
            names: list[str] = []

            def command() -> ServiceResult[bool]:
                """Record caller thread name."""
                try:
                    names.append(threading.current_thread().name)
                    return ServiceResult.s_Ok(True)
                except Exception:
                    raise
                finally:
                    pass

            assert executor.m_is_attached() is False
            assert executor.m_execute(command).m_is_ok()
            assert names == [threading.current_thread().name]
        except Exception:
            raise
        finally:
            pass

    def test_a_drain_never_asks_an_empty_queue(self) -> None:
        """The DSP worker drains on every pass: asking an empty queue raises an exception."""
        try:
            watched_queue = MagicMock(wraps=queue.SimpleQueue())
            with patch("queue.SimpleQueue", return_value=watched_queue):
                executor = WorkerCommandExecutor()
            assert executor.m_drain() == 0
            assert watched_queue.get_nowait.call_count == 0
            executor.m_get_queue().put(PendingCommand(lambda: ServiceResult.s_Ok(True)))
            assert executor.m_drain() == 1
            assert watched_queue.get_nowait.call_count == 1
        except Exception:
            raise
        finally:
            pass

    def test_commands_run_on_the_worker_thread_in_fifo_order_per_producer(self) -> None:
        """Verify concurrent multi-producer commands preserve per-producer FIFO ordering."""
        try:
            executor = WorkerCommandExecutor()
            worker = DrainThread(executor)
            worker.m_start()
            executed: list[tuple[int, int, str]] = []
            failures: list[str] = []

            def producer(pid: int) -> bool:
                """Submit PER_PRODUCER indexed commands from producer thread ``pid``."""
                try:
                    for seq in range(ExecutorTestConstants.PER_PRODUCER):

                        def command(pid: int = pid, seq: int = seq) -> ServiceResult[bool]:
                            """Append producer sequence tuple on worker thread."""
                            try:
                                executed.append((pid, seq, threading.current_thread().name))
                                return ServiceResult.s_Ok(True)
                            except Exception:
                                raise
                            finally:
                                pass

                        res = executor.m_execute(command, ExecutorTestConstants.LONG_TIMEOUT_S)
                        if res.m_is_err():
                            failures.append(res.m_get_message())
                    return True
                except Exception:
                    raise
                finally:
                    pass

            threads = [
                threading.Thread(target=producer, args=(pid,))
                for pid in range(ExecutorTestConstants.PRODUCERS)
            ]
            try:
                for t in threads:
                    t.start()
                for t in threads:
                    t.join(timeout=ExecutorTestConstants.JOIN_S * 3)
            finally:
                worker.m_stop()

            assert failures == []
            assert (
                len(executed)
                == ExecutorTestConstants.PRODUCERS * ExecutorTestConstants.PER_PRODUCER
            )
            assert {name for _, _, name in executed} == {ExecutorTestConstants.RESULT_THREAD_NAME}
            for pid in range(ExecutorTestConstants.PRODUCERS):
                seqs = [seq for p, seq, _ in executed if p == pid]
                assert seqs == list(range(ExecutorTestConstants.PER_PRODUCER))
        except Exception:
            raise
        finally:
            pass

    def test_command_exception_is_an_error_result_and_the_worker_survives(
        self, logged_failures: list[str]
    ) -> None:
        """Verify command exceptions return ERROR results without crashing worker thread."""
        try:
            executor = WorkerCommandExecutor()
            worker = DrainThread(executor)
            worker.m_start()
            try:

                def failing() -> ServiceResult[bool]:
                    """Raise deterministic test ValueError."""
                    try:
                        raise ValueError(ExecutorTestConstants.MSG_BOOM)
                    finally:
                        pass

                bad = executor.m_execute(failing, ExecutorTestConstants.LONG_TIMEOUT_S)
                good = executor.m_execute(
                    lambda: ServiceResult.s_Ok(True), ExecutorTestConstants.LONG_TIMEOUT_S
                )
                assert bad.m_is_err()
                assert any(ExecutorTestConstants.MSG_BOOM in entry for entry in logged_failures)
                assert good.m_is_ok()
                assert worker.m_is_alive()
            finally:
                worker.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_timeout_cancels_an_unstarted_command_so_it_never_runs_late(self) -> None:
        """Verify timed-out unstarted commands cannot execute during subsequent drains."""
        try:
            executor = WorkerCommandExecutor()
            worker = DrainThread(executor, drain=False)
            worker.m_start()
            ran: list[bool] = []
            try:
                res = executor.m_execute(
                    lambda: ServiceResult.s_Ok(ran.append(True) is None),
                    ExecutorTestConstants.SHORT_TIMEOUT_S,
                )
                assert res.m_is_err() and res.m_get_code() == StatusCode.ERROR
                assert res.m_get_message() == CommandExecutorConstants.MSG_TIMEOUT
                assert executor.m_drain() == 0
                assert ran == []
            finally:
                worker.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_a_command_already_started_is_waited_for_after_the_timeout(self) -> None:
        """Verify in-flight claimed commands finish execution cleanly even past timeout."""
        try:
            executor = WorkerCommandExecutor()
            worker = DrainThread(executor)
            worker.m_start()
            started, grace = threading.Event(), threading.Event()
            waits: list[float] = []
            try:

                def slow() -> ServiceResult[str]:
                    """Finish only after the caller's first wait has timed out."""
                    try:
                        started.set()
                        grace.wait(ExecutorTestConstants.JOIN_S)
                        return ServiceResult.s_Ok(ExecutorTestConstants.RESULT_OK)
                    except Exception:
                        raise
                    finally:
                        pass

                wait = self.s_CountTimeoutsFrom(started, grace, waits)
                with patch.object(PendingCommand, "m_wait", autospec=True, side_effect=wait):
                    res = executor.m_execute(slow, ExecutorTestConstants.SHORT_TIMEOUT_S)
                assert res.m_is_ok() and res.m_get_data() == ExecutorTestConstants.RESULT_OK
                assert len(waits) == 2
            finally:
                worker.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_a_command_outlasting_the_grace_time_is_reported_and_runs_once(self) -> None:
        """The caller gets 'still running'; the change still takes effect, exactly once."""
        try:
            executor = WorkerCommandExecutor()
            worker = DrainThread(executor)
            worker.m_start()
            started, release = threading.Event(), threading.Event()
            waits: list[float] = []
            ran: list[bool] = []
            try:

                def stuck() -> ServiceResult[bool]:
                    """Hold the worker until the caller has given up."""
                    try:
                        started.set()
                        release.wait(ExecutorTestConstants.LONG_TIMEOUT_S)
                        ran.append(True)
                        return ServiceResult.s_Ok(True)
                    except Exception:
                        raise
                    finally:
                        pass

                wait = self.s_CountTimeoutsFrom(started, threading.Event(), waits)
                with (
                    patch.object(PendingCommand, "m_wait", autospec=True, side_effect=wait),
                    patch.object(CommandExecutorConstants, "CLAIMED_GRACE_S", 0.05),
                ):
                    res = executor.m_execute(stuck, ExecutorTestConstants.SHORT_TIMEOUT_S)
                assert res.m_is_err() and res.m_get_code() == StatusCode.ERROR
                assert res.m_get_message() == CommandExecutorConstants.MSG_STILL_RUNNING
                assert waits == [ExecutorTestConstants.SHORT_TIMEOUT_S, 0.05]
                assert ran == []
                release.set()
            finally:
                release.set()
                worker.m_stop()
            assert ran == [True]
        except Exception:
            raise
        finally:
            pass

    def test_detach_drains_pending_commands_and_switches_to_inline(self) -> None:
        """Verify m_detach_worker drains queued commands inline on detach caller."""
        try:
            executor = WorkerCommandExecutor()
            worker = DrainThread(executor, drain=False)
            worker.m_start()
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
                """Submit command from background thread and record outcome."""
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
                worker.m_halt()
                assert executor.m_detach_worker(worker.m_get_thread()) is True
                submitter.join(timeout=ExecutorTestConstants.JOIN_S)
            finally:
                worker.m_stop()

            assert len(outcome) == 1 and outcome[0].m_is_ok()
            assert names == [threading.current_thread().name]
            assert executor.m_is_attached() is False
        except Exception:
            raise
        finally:
            pass

    def test_timeout_after_the_worker_detached_runs_the_command_inline(self) -> None:
        """Verify m_resolve_timeout executes command inline when no worker is attached."""
        try:
            executor = WorkerCommandExecutor()
            ran: list[str] = []

            def command() -> ServiceResult[str]:
                """Record caller thread name."""
                try:
                    ran.append(threading.current_thread().name)
                    return ServiceResult.s_Ok(ExecutorTestConstants.RESULT_OK)
                except Exception:
                    raise
                finally:
                    pass

            pending: PendingCommand[str] = PendingCommand(command)
            res = executor.m_resolve_timeout(pending)
            assert res.m_is_ok() and res.m_get_data() == ExecutorTestConstants.RESULT_OK
            assert ran == [threading.current_thread().name]
        except Exception:
            raise
        finally:
            pass

    def test_call_from_the_worker_thread_runs_inline_without_deadlock(self) -> None:
        """Verify re-entrant m_execute from the worker thread runs inline immediately."""
        try:
            executor = WorkerCommandExecutor()
            worker = DrainThread(executor)
            worker.m_start()
            try:
                inner_names: list[str] = []

                def inner() -> ServiceResult[bool]:
                    """Record thread name inside re-entrant command."""
                    try:
                        inner_names.append(threading.current_thread().name)
                        return ServiceResult.s_Ok(True)
                    except Exception:
                        raise
                    finally:
                        pass

                def outer() -> ServiceResult[bool]:
                    """Invoke inner command from within worker drain."""
                    try:
                        return executor.m_execute(inner, ExecutorTestConstants.SHORT_TIMEOUT_S)
                    except Exception:
                        raise
                    finally:
                        pass

                res = executor.m_execute(outer, ExecutorTestConstants.LONG_TIMEOUT_S)
                assert res.m_is_ok()
                assert inner_names == [ExecutorTestConstants.RESULT_THREAD_NAME]
            finally:
                worker.m_stop()
        except Exception:
            raise
        finally:
            pass
