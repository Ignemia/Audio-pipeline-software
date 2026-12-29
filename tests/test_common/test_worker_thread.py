"""WorkerThread: one thread at a time, also when a stop takes too long."""

import threading
import time
from unittest.mock import Mock

import pytest

from src.common import WorkerThread
from src.dsp_core import DspLog, DspLogSeverity
from tests.support.recording_dsp_log_sink import RecordingDspLogSink


class TestWorkerThread:
    """The body counts its rounds and can be made to hang."""

    @staticmethod
    def c_WaitFor(is_true: object, seconds: float = 5.0) -> bool:
        """Poll a condition."""
        try:
            deadline = time.perf_counter() + seconds
            while time.perf_counter() < deadline:
                if callable(is_true) and is_true():
                    return True
                time.sleep(0.002)
            return False
        except Exception:
            raise
        finally:
            pass

    def test_start_stop_start(self) -> None:
        """prepare runs for every new thread and not for one that already runs."""
        rounds: list[int] = []
        prepared: list[int] = []

        def _body() -> None:
            """Count until told to stop."""
            try:
                while worker.m_begin_round():
                    rounds.append(threading.get_ident())
                    time.sleep(0.001)
            finally:
                pass

        worker = WorkerThread("test", _body)
        try:
            assert not worker.m_is_running()
            assert worker.m_stop(1.0).m_is_ok()
            assert worker.m_start(lambda: prepared.append(1)).m_get_data() is True
            assert worker.m_start(lambda: prepared.append(1)).m_get_data() is False
            assert self.c_WaitFor(lambda: len(rounds) > 3)
            assert worker.m_stop(1.0).m_is_ok() and not worker.m_is_running()
            seen = len(rounds)
            assert worker.m_start(lambda: prepared.append(1)).m_get_data() is True
            assert self.c_WaitFor(lambda: len(rounds) > seen)
            assert len(prepared) == 2
        except Exception:
            raise
        finally:
            worker.m_stop(1.0)

    def test_thread_that_was_too_busy_to_stop_goes_on(self) -> None:
        """The next start takes the stop request back; no second thread appears."""
        entered = threading.Event()
        gate = threading.Event()
        threads: set[int] = set()
        rounds: list[int] = []

        def _body() -> None:
            """Hang in the first round."""
            try:
                while worker.m_begin_round():
                    threads.add(threading.get_ident())
                    entered.set()
                    gate.wait(5.0)
                    rounds.append(1)
                    time.sleep(0.001)
            finally:
                pass

        worker = WorkerThread("test", _body)
        try:
            assert worker.m_start().m_is_ok() and entered.wait(5.0)
            assert worker.m_stop(0.02).m_is_err() and worker.m_is_running()
            assert worker.m_start().m_get_data() is False
            gate.set()
            assert self.c_WaitFor(lambda: len(rounds) > 5)
            assert len(threads) == 1
        except Exception:
            raise
        finally:
            gate.set()
            worker.m_stop(1.0)

    def test_thread_that_is_leaving_is_replaced(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A body that already saw the stop never comes back; a new thread takes over."""
        leaving = threading.Event()
        gate = threading.Event()
        threads: list[int] = []
        monkeypatch.setattr(WorkerThread, "LEAVE_TIMEOUT_S", 10.0)
        # Opens while the next start waits for the leaving thread; early is harmless too.
        opener = threading.Timer(0.05, gate.set)

        def _body() -> None:
            """See the stop, then stay until the gate opens."""
            try:
                threads.append(1)
                while worker.m_begin_round():
                    time.sleep(0.001)
                leaving.set()
                gate.wait(5.0)
            finally:
                pass

        worker = WorkerThread("test", _body)
        try:
            assert worker.m_start().m_is_ok()
            assert worker.m_stop(0.02).m_is_err() and leaving.wait(5.0)
            opener.start()
            assert worker.m_start().m_get_data() is True
            assert self.c_WaitFor(lambda: len(threads) == 2) and worker.m_is_running()
        except Exception:
            raise
        finally:
            gate.set()
            assert worker.m_stop(5.0).m_is_ok()

    def test_a_resting_thread_stops_at_once(self) -> None:
        """m_wait_for_stop keeps the rhythm and ends early when a stop is asked for."""
        rounds: list[int] = []

        def _body() -> None:
            """Two short rests, then a very long one."""
            try:
                while not worker.m_wait_for_stop(0.001 if len(rounds) < 2 else 30.0):
                    rounds.append(1)
            finally:
                pass

        worker = WorkerThread("test", _body)
        try:
            assert worker.m_start().m_is_ok()
            assert self.c_WaitFor(lambda: len(rounds) == 2)
            started = time.perf_counter()
            assert worker.m_stop(5.0).m_is_ok()
            assert time.perf_counter() - started < 1.0 and len(rounds) == 2
        except Exception:
            raise
        finally:
            worker.m_stop(1.0)

    def test_looking_for_a_stop_request_does_not_end_the_worker(self) -> None:
        """The pure question leaves the request free to be taken back by the next start."""
        gate = threading.Event()
        rounds: list[int] = []

        def _body() -> None:
            """Wait for the test, then count one round."""
            try:
                gate.wait(5.0)
                while worker.m_begin_round():
                    rounds.append(1)
                    time.sleep(0.001)
            finally:
                pass

        worker = WorkerThread("test", _body)
        try:
            assert worker.m_start().m_is_ok() and not worker.m_is_stop_requested()
            worker.m_request_stop()
            assert worker.m_is_stop_requested()
            assert worker.m_start().m_get_data() is False
            assert not worker.m_is_stop_requested()
            gate.set()
            assert self.c_WaitFor(lambda: len(rounds) > 3)
        except Exception:
            raise
        finally:
            gate.set()
            worker.m_stop(5.0)

    def test_a_thread_that_could_not_start_is_forgotten(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A refused start is reported; the worker can be stopped and started afterwards."""
        worker = WorkerThread("test", lambda: None)
        try:
            with monkeypatch.context() as patch:
                patch.setattr(
                    threading.Thread, "start", Mock(side_effect=RuntimeError("no more threads"))
                )
                assert worker.m_start().m_is_err()
            assert worker.m_stop(5.0).m_is_ok()
            assert worker.m_start().m_get_data() is True
        except Exception:
            raise
        finally:
            worker.m_stop(5.0)

    def test_body_that_crashed_can_be_started_again(self) -> None:
        """An error ends the thread; the next start is a fresh one."""
        runs: list[int] = []

        def _body() -> None:
            """Fail at once."""
            try:
                runs.append(1)
                raise ValueError("broken")
            finally:
                pass

        worker = WorkerThread("test", _body)
        try:
            for count in (1, 2):
                assert worker.m_start().m_is_ok()
                assert self.c_WaitFor(lambda: not worker.m_is_running())
                assert len(runs) == count
        except Exception:
            raise
        finally:
            pass

    def test_two_starts_at_once_give_one_thread(self) -> None:
        """The second start waits for the first and finds its thread running."""
        entered = threading.Event()
        gate = threading.Event()
        bodies: list[int] = []
        answers: list[bool | None] = []

        def _body() -> None:
            """Count the thread, then rest until the stop."""
            try:
                bodies.append(1)
                worker.m_wait_for_stop(30.0)
            finally:
                pass

        def _hold() -> None:
            """Keep the first start between its check and its new thread."""
            entered.set()
            gate.wait(10.0)

        worker = WorkerThread("test", _body)
        first = threading.Thread(target=lambda: answers.append(worker.m_start(_hold).m_get_data()))
        second = threading.Thread(target=lambda: answers.append(worker.m_start().m_get_data()))
        try:
            first.start()
            assert entered.wait(5.0)
            second.start()
            second.join(0.2)  # a start that does not wait would be done now
            gate.set()
            first.join(5.0)
            second.join(5.0)
            assert answers == [True, False]
            assert self.c_WaitFor(lambda: len(bodies) == 1) and worker.m_stop(5.0).m_is_ok()
            assert len(bodies) == 1
        except Exception:
            raise
        finally:
            gate.set()
            worker.m_stop(5.0)

    def test_a_dead_thread_is_logged_with_its_name_and_cause(self) -> None:
        """Both ways a body reports a failure leave a log line; a clean end leaves none."""

        def _crash() -> bool:
            """Fail like the body of the equalizer worker."""
            raise ValueError("broken")

        sink = RecordingDspLogSink()
        DspLog.s_InstallSink(sink)
        try:
            for name, body in (
                ("crashed", _crash),
                ("gave-up", lambda: False),
                ("clean", lambda: True),
                ("zero", lambda: 0),  # the voice detector's word for success
            ):
                worker = WorkerThread(name, body)
                assert worker.m_start().m_is_ok() and worker.m_stop(5.0).m_is_ok()
            assert [entry[:3] for entry in sink.m_entries] == [
                (DspLogSeverity.ERROR, "crashed", WorkerThread.MSG_ENDED_BADLY),
                (DspLogSeverity.ERROR, "gave-up", WorkerThread.MSG_ENDED_BADLY),
            ]
            assert isinstance(sink.m_payloads[0][0], ValueError)
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)

    def test_a_thread_that_never_leaves_is_reported(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Start fails instead of running two threads."""
        leaving = threading.Event()
        gate = threading.Event()
        monkeypatch.setattr(WorkerThread, "LEAVE_TIMEOUT_S", 0.02)

        def _body() -> None:
            """See the stop, then hang."""
            try:
                while worker.m_begin_round():
                    time.sleep(0.001)
                leaving.set()
                gate.wait(5.0)
            finally:
                pass

        worker = WorkerThread("test", _body)
        try:
            assert worker.m_start().m_is_ok()
            assert worker.m_stop(0.05).m_is_err() and leaving.wait(5.0)
            assert worker.m_start().m_is_err()
        except Exception:
            raise
        finally:
            gate.set()
            assert worker.m_stop(1.0).m_is_ok()

    def test_process_waits_for_a_thread_that_is_not_a_daemon(self) -> None:
        """is_daemon reaches the thread; a body may ask itself to stop without waiting."""
        try:
            seen: list[bool] = []

            def body() -> None:
                """Note the thread kind and ask to stop from inside."""
                seen.append(threading.current_thread().daemon)
                seen.append(worker.m_request_stop())
                seen.append(worker.m_wait_for_stop(5.0))

            worker = WorkerThread("test-non-daemon", body, is_daemon=False)
            assert worker.m_start().m_is_ok()
            assert worker.m_stop(5.0).m_is_ok()
            assert seen == [False, True, True]
        except Exception:
            raise
        finally:
            pass
