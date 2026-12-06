"""Single-writer node command executors (Task 12-002B Part 3a): routing, timeout, cancel, drain."""

import threading
import time

from src.audio.command_executor_constants import CommandExecutorConstants
from src.audio.inline_command_executor import InlineCommandExecutor
from src.audio.pending_command import PendingCommand
from src.audio.worker_command_executor import WorkerCommandExecutor
from src.dsp_core import ServiceResult, StatusCode


class ExecutorTestConstants:
    """Timings and counts; waits are generous so the tests stay stable on slow CI runners."""

    SHORT_TIMEOUT_S: float = 0.1
    LONG_TIMEOUT_S: float = 3.0
    SLOW_COMMAND_S: float = 0.4
    JOIN_S: float = 3.0
    POLL_S: float = 0.002
    PRODUCERS: int = 4
    PER_PRODUCER: int = 25
    RESULT_OK: str = "done"
    RESULT_THREAD_NAME: str = "ResonantAudioTestDrainThread"
    MSG_BOOM: str = "boom"


class DrainThread:
    """Stand-in for the DSP worker: drains the executor until stopped (or never, if disabled)."""

    def __init__(self, executor: WorkerCommandExecutor, drain: bool = True) -> None:
        self._executor: WorkerCommandExecutor = executor
        self._drain: bool = drain
        self._stop: threading.Event = threading.Event()
        self._thread: threading.Thread = threading.Thread(
            target=self._run,
            name=ExecutorTestConstants.RESULT_THREAD_NAME,
            daemon=True,
        )

    def start(self) -> bool:
        self._executor.attach_worker(self._thread)
        self._thread.start()
        return True

    def stop(self) -> bool:
        self._stop.set()
        self._thread.join(timeout=ExecutorTestConstants.JOIN_S)
        self._executor.detach_worker(self._thread)
        return not self._thread.is_alive()

    def is_alive(self) -> bool:
        return self._thread.is_alive()

    def halt(self) -> bool:
        """Stop and join the thread without detaching it (the owner detaches separately)."""
        self._stop.set()
        self._thread.join(timeout=ExecutorTestConstants.JOIN_S)
        return not self._thread.is_alive()

    def get_thread(self) -> threading.Thread:
        return self._thread

    def _run(self) -> bool:
        while not self._stop.is_set():
            if self._drain:
                self._executor.drain()
            time.sleep(ExecutorTestConstants.POLL_S)
        return True


class TestInlineCommandExecutor:
    """Inline execution is the safe default whenever no DSP worker is processing audio."""

    def test_runs_on_caller_thread_and_returns_the_command_result(self) -> None:
        names: list[str] = []

        def command() -> ServiceResult[str]:
            names.append(threading.current_thread().name)
            return ServiceResult.s_Ok(ExecutorTestConstants.RESULT_OK)

        res = InlineCommandExecutor().execute(command)
        assert res.m_is_ok() and res.m_get_data() == ExecutorTestConstants.RESULT_OK
        assert names == [threading.current_thread().name]

    def test_exception_becomes_error_result(self) -> None:
        def command() -> ServiceResult[str]:
            raise RuntimeError(ExecutorTestConstants.MSG_BOOM)

        res = InlineCommandExecutor().execute(command)
        assert res.m_is_err() and res.m_get_code() == StatusCode.ERROR
        assert CommandExecutorConstants.MSG_COMMAND_FAILED in res.m_get_message()
        assert ExecutorTestConstants.MSG_BOOM in res.m_get_message()


class TestPendingCommand:
    """The claim token lets exactly one side own a command without ever blocking."""

    def test_only_the_first_claim_wins(self) -> None:
        pending: PendingCommand[str] = PendingCommand(
            lambda: ServiceResult.s_Ok(ExecutorTestConstants.RESULT_OK)
        )
        assert pending.try_claim() is True
        assert pending.try_claim() is False

    def test_unrun_command_reports_no_result(self) -> None:
        pending: PendingCommand[str] = PendingCommand(
            lambda: ServiceResult.s_Ok(ExecutorTestConstants.RESULT_OK)
        )
        res = pending.get_result()
        assert res.m_is_err() and res.m_get_message() == CommandExecutorConstants.MSG_NO_RESULT


class TestWorkerCommandExecutor:
    """Queue, claim, timeout, cancel, drain-on-detach, and re-entrancy behavior."""

    def test_unattached_executor_runs_inline(self) -> None:
        executor = WorkerCommandExecutor()
        names: list[str] = []

        def command() -> ServiceResult[bool]:
            names.append(threading.current_thread().name)
            return ServiceResult.s_Ok(True)

        assert executor.is_attached() is False
        assert executor.execute(command).m_is_ok()
        assert names == [threading.current_thread().name]

    def test_commands_run_on_the_worker_thread_in_fifo_order_per_producer(self) -> None:
        executor = WorkerCommandExecutor()
        worker = DrainThread(executor)
        worker.start()
        executed: list[tuple[int, int, str]] = []
        failures: list[str] = []

        def producer(pid: int) -> bool:
            for seq in range(ExecutorTestConstants.PER_PRODUCER):

                def command(pid: int = pid, seq: int = seq) -> ServiceResult[bool]:
                    executed.append((pid, seq, threading.current_thread().name))
                    return ServiceResult.s_Ok(True)

                res = executor.execute(command, ExecutorTestConstants.LONG_TIMEOUT_S)
                if res.m_is_err():
                    failures.append(res.m_get_message())
            return True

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
            worker.stop()

        assert failures == []
        assert len(executed) == ExecutorTestConstants.PRODUCERS * ExecutorTestConstants.PER_PRODUCER
        assert {name for _, _, name in executed} == {ExecutorTestConstants.RESULT_THREAD_NAME}
        for pid in range(ExecutorTestConstants.PRODUCERS):
            seqs = [seq for p, seq, _ in executed if p == pid]
            assert seqs == list(range(ExecutorTestConstants.PER_PRODUCER))

    def test_command_exception_is_an_error_result_and_the_worker_survives(self) -> None:
        executor = WorkerCommandExecutor()
        worker = DrainThread(executor)
        worker.start()
        try:

            def failing() -> ServiceResult[bool]:
                raise ValueError(ExecutorTestConstants.MSG_BOOM)

            bad = executor.execute(failing, ExecutorTestConstants.LONG_TIMEOUT_S)
            good = executor.execute(
                lambda: ServiceResult.s_Ok(True), ExecutorTestConstants.LONG_TIMEOUT_S
            )
            assert bad.m_is_err() and ExecutorTestConstants.MSG_BOOM in bad.m_get_message()
            assert good.m_is_ok()
            assert worker.is_alive()
        finally:
            worker.stop()

    def test_timeout_cancels_an_unstarted_command_so_it_never_runs_late(self) -> None:
        executor = WorkerCommandExecutor()
        worker = DrainThread(executor, drain=False)
        worker.start()
        ran: list[bool] = []
        try:
            res = executor.execute(
                lambda: ServiceResult.s_Ok(ran.append(True) is None),
                ExecutorTestConstants.SHORT_TIMEOUT_S,
            )
            assert res.m_is_err() and res.m_get_code() == StatusCode.ERROR
            assert res.m_get_message() == CommandExecutorConstants.MSG_TIMEOUT
            assert executor.drain() == 0
            assert ran == []
        finally:
            worker.stop()

    def test_a_command_already_started_is_waited_for_after_the_timeout(self) -> None:
        executor = WorkerCommandExecutor()
        worker = DrainThread(executor)
        worker.start()
        try:

            def slow() -> ServiceResult[str]:
                time.sleep(ExecutorTestConstants.SLOW_COMMAND_S)
                return ServiceResult.s_Ok(ExecutorTestConstants.RESULT_OK)

            res = executor.execute(slow, ExecutorTestConstants.SHORT_TIMEOUT_S)
            assert res.m_is_ok() and res.m_get_data() == ExecutorTestConstants.RESULT_OK
        finally:
            worker.stop()

    def test_detach_drains_pending_commands_and_switches_to_inline(self) -> None:
        executor = WorkerCommandExecutor()
        worker = DrainThread(executor, drain=False)
        worker.start()
        names: list[str] = []
        outcome: list[ServiceResult[bool]] = []

        def command() -> ServiceResult[bool]:
            names.append(threading.current_thread().name)
            return ServiceResult.s_Ok(True)

        def submit() -> bool:
            outcome.append(executor.execute(command, ExecutorTestConstants.LONG_TIMEOUT_S))
            return True

        submitter = threading.Thread(target=submit)
        try:
            submitter.start()
            deadline = time.monotonic() + ExecutorTestConstants.JOIN_S
            while executor._queue.qsize() == 0 and time.monotonic() < deadline:
                time.sleep(ExecutorTestConstants.POLL_S)
            assert executor._queue.qsize() == 1
            worker.halt()
            assert executor.detach_worker(worker.get_thread()) is True
            submitter.join(timeout=ExecutorTestConstants.JOIN_S)
        finally:
            worker.stop()

        assert len(outcome) == 1 and outcome[0].m_is_ok()
        assert names == [threading.current_thread().name]
        assert executor.is_attached() is False

    def test_timeout_after_the_worker_detached_runs_the_command_inline(self) -> None:
        executor = WorkerCommandExecutor()
        ran: list[str] = []

        def command() -> ServiceResult[str]:
            ran.append(threading.current_thread().name)
            return ServiceResult.s_Ok(ExecutorTestConstants.RESULT_OK)

        pending: PendingCommand[str] = PendingCommand(command)
        res = executor._resolve_timeout(pending)
        assert res.m_is_ok() and res.m_get_data() == ExecutorTestConstants.RESULT_OK
        assert ran == [threading.current_thread().name]

    def test_call_from_the_worker_thread_runs_inline_without_deadlock(self) -> None:
        executor = WorkerCommandExecutor()
        worker = DrainThread(executor)
        worker.start()
        try:
            inner_names: list[str] = []

            def inner() -> ServiceResult[bool]:
                inner_names.append(threading.current_thread().name)
                return ServiceResult.s_Ok(True)

            def outer() -> ServiceResult[bool]:
                return executor.execute(inner, ExecutorTestConstants.SHORT_TIMEOUT_S)

            res = executor.execute(outer, ExecutorTestConstants.LONG_TIMEOUT_S)
            assert res.m_is_ok()
            assert inner_names == [ExecutorTestConstants.RESULT_THREAD_NAME]
        finally:
            worker.stop()


class TestOwnershipAwareDetach:
    """A stale worker can never detach its successor (KD-004 follow-up, M12 review finding 4)."""

    def test_stale_worker_detach_is_a_no_op_and_the_new_worker_keeps_its_commands(self) -> None:
        executor = WorkerCommandExecutor()
        old = DrainThread(executor)
        old.start()
        old.halt()
        assert executor.detach_worker(old.get_thread()) is True
        new = DrainThread(executor)
        new.start()
        try:
            assert executor.detach_worker(old.get_thread()) is False
            assert executor.is_attached() is True
            assert executor.is_attached_worker(new.get_thread()) is True
            assert executor.is_attached_worker(old.get_thread()) is False
            res = executor.execute(
                lambda: ServiceResult.s_Ok(threading.current_thread().name),
                ExecutorTestConstants.LONG_TIMEOUT_S,
            )
            assert res.m_get_data() == ExecutorTestConstants.RESULT_THREAD_NAME
        finally:
            new.stop()
        assert executor.is_attached() is False

    def test_stale_detach_does_not_drain_commands_queued_for_the_new_worker(self) -> None:
        executor = WorkerCommandExecutor()
        old = DrainThread(executor)
        old.start()
        old.halt()
        executor.detach_worker(old.get_thread())
        new = DrainThread(executor, drain=False)
        new.start()
        names: list[str] = []
        outcome: list[ServiceResult[bool]] = []

        def command() -> ServiceResult[bool]:
            names.append(threading.current_thread().name)
            return ServiceResult.s_Ok(True)

        def submit() -> bool:
            outcome.append(executor.execute(command, ExecutorTestConstants.LONG_TIMEOUT_S))
            return True

        submitter = threading.Thread(target=submit)
        try:
            submitter.start()
            deadline = time.monotonic() + ExecutorTestConstants.JOIN_S
            while executor._queue.qsize() == 0 and time.monotonic() < deadline:
                time.sleep(ExecutorTestConstants.POLL_S)
            assert executor._queue.qsize() == 1
            assert executor.detach_worker(old.get_thread()) is False
            assert executor._queue.qsize() == 1
            assert names == []
            assert executor.is_attached() is True
        finally:
            new.stop()
            submitter.join(timeout=ExecutorTestConstants.JOIN_S)
        assert len(outcome) == 1 and outcome[0].m_is_ok()

    def test_detaching_a_running_worker_from_another_thread_fails_queued_commands(self) -> None:
        executor = WorkerCommandExecutor()
        worker = DrainThread(executor, drain=False)
        worker.start()
        ran: list[bool] = []
        outcome: list[ServiceResult[bool]] = []

        def submit() -> bool:
            outcome.append(
                executor.execute(
                    lambda: ServiceResult.s_Ok(ran.append(True) is None),
                    ExecutorTestConstants.LONG_TIMEOUT_S,
                )
            )
            return True

        submitter = threading.Thread(target=submit)
        try:
            submitter.start()
            deadline = time.monotonic() + ExecutorTestConstants.JOIN_S
            while executor._queue.qsize() == 0 and time.monotonic() < deadline:
                time.sleep(ExecutorTestConstants.POLL_S)
            assert worker.is_alive()
            assert executor.detach_worker(worker.get_thread()) is True
            submitter.join(timeout=ExecutorTestConstants.JOIN_S)
        finally:
            worker.stop()
        assert ran == []
        assert len(outcome) == 1 and outcome[0].m_is_err()
        assert outcome[0].m_get_message() == CommandExecutorConstants.MSG_DETACHED
        assert executor.is_attached() is False

    def test_detaching_from_the_worker_thread_itself_drains_inline(self) -> None:
        executor = WorkerCommandExecutor()
        names: list[str] = []
        results: list[bool] = []

        def run_as_worker() -> bool:
            me = threading.current_thread()
            executor.attach_worker(me)
            pending: PendingCommand[bool] = PendingCommand(
                lambda: ServiceResult.s_Ok(names.append(threading.current_thread().name) is None)
            )
            executor._queue.put(pending)
            results.append(executor.detach_worker(me))
            results.append(pending.get_result().m_is_ok())
            return True

        thread = threading.Thread(
            target=run_as_worker, name=ExecutorTestConstants.RESULT_THREAD_NAME
        )
        thread.start()
        thread.join(timeout=ExecutorTestConstants.JOIN_S)
        assert results == [True, True]
        assert names == [ExecutorTestConstants.RESULT_THREAD_NAME]
        assert executor.is_attached() is False

    def test_detach_without_any_attached_worker_returns_false(self) -> None:
        executor = WorkerCommandExecutor()
        assert executor.detach_worker(threading.current_thread()) is False
        assert executor.is_attached() is False
