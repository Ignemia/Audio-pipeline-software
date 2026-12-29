"""PeriodicWorker: one step per interval, until stopped."""

import threading

from src.common import PeriodicWorker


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
