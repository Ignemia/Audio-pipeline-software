"""T-ORR-06: OutputReconnectSupervisor backoff and thread lifecycle."""

import threading

from src.api import OutputReconnectSupervisor


class TestOutputReconnectSupervisor:
    """Backoff doubles after a pass with attempts, resets after a quiet one; start/stop join."""

    def test_backoff_doubles_to_max_and_resets(self) -> None:
        """2 -> 4 -> 8 -> 16 -> 30 -> 30 while passes attempt; back to 2 after a quiet pass."""
        try:
            results = [1, 1, 1, 1, 1, 1, 0, 1]
            sup = OutputReconnectSupervisor(lambda: results.pop(0), 2.0, 30.0)
            waits = [sup.m_tick() for _ in range(8)]
            assert waits == [4.0, 8.0, 16.0, 30.0, 30.0, 30.0, 2.0, 4.0]
        except Exception:
            raise
        finally:
            pass

    def test_failing_pass_backs_off(self) -> None:
        """A raising pass is treated as failing, never kills the supervisor."""
        try:

            def fn_raise() -> int:
                raise RuntimeError("boom")

            sup = OutputReconnectSupervisor(fn_raise, 2.0, 30.0)
            assert sup.m_tick() == 4.0
        except Exception:
            raise
        finally:
            pass

    def test_thread_runs_passes_and_stops(self) -> None:
        """The daemon thread runs passes at the base interval; m_stop joins within the timeout."""
        try:
            calls = threading.Event()
            count = [0]

            def fn_retry() -> int:
                count[0] += 1
                if count[0] >= 3:
                    calls.set()
                return 0

            sup = OutputReconnectSupervisor(fn_retry, 0.01, 0.05)
            assert sup.m_start()
            assert sup.m_is_running()
            assert calls.wait(2.0)
            assert sup.m_stop(2.0)
            assert not sup.m_is_running()
        except Exception:
            raise
        finally:
            pass
