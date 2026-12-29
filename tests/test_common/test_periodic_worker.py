"""PeriodicWorker: one step per interval, until stopped."""

import threading

import pytest

from src.common import FixedRateLoop, PeriodicWorker
from src.dsp_core import DspLog


class TestPeriodicWorker:
    """The step counts its rounds and fails on the first one."""

    def test_a_failed_step_does_not_end_the_rhythm(self) -> None:
        """The step runs again after it raised, and stop ends the thread."""
        try:
            rounds: list[int] = []
            went_on = threading.Event()

            def _step() -> None:
                """Raise in the first round, report the second."""
                try:
                    rounds.append(1)
                    if len(rounds) == 1:
                        raise ValueError("first round")
                    went_on.set()
                finally:
                    pass

            worker = PeriodicWorker("PeriodicWorkerTest", 0.001, _step)
            assert worker.m_start().m_is_ok()
            assert went_on.wait(5.0)
            assert worker.m_stop(5.0).m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_a_run_of_failures_is_logged_once(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Only the first failure after a working step reaches the log, with its cause."""
        try:
            logged: list[tuple[str, BaseException | None]] = []
            outcomes = [False, False, True, False, False]
            done = threading.Event()

            def _log(_message: str, component: str = "", exc: BaseException | None = None) -> bool:
                """Keep what would have been written."""
                try:
                    logged.append((component, exc))
                    return True
                finally:
                    pass

            def _step() -> bool:
                """Work or raise as listed, then report the end."""
                try:
                    if not outcomes:
                        done.set()
                    elif not outcomes.pop(0):
                        raise ValueError("step")
                    return True
                finally:
                    pass

            monkeypatch.setattr(DspLog, "s_Error", _log)
            worker = PeriodicWorker("PeriodicLogTest", 0.001, _step)
            assert worker.m_start().m_is_ok()
            assert done.wait(5.0)
            assert worker.m_stop(5.0).m_is_ok()
            assert [component for component, _ in logged] == ["PeriodicLogTest"] * 2
            assert all(isinstance(cause, ValueError) for _, cause in logged)
        except Exception:
            raise
        finally:
            pass

    def test_a_fixed_rate_loop_passes_the_cause_on(self) -> None:
        """An error of a step ends the loop and keeps what went wrong."""
        try:

            def _step() -> bool:
                """Raise."""
                try:
                    raise ValueError("step")
                finally:
                    pass

            def _wait(_seconds: float) -> bool:
                """End after one round."""
                try:
                    return True
                finally:
                    pass

            with pytest.raises(RuntimeError) as raised:
                FixedRateLoop.s_Run(_step, 0.0, float, _wait)
            assert isinstance(raised.value.__cause__, ValueError)
        except Exception:
            raise
        finally:
            pass
