"""T-ORR-06: ReconnectSupervisor backoff and thread lifecycle."""

import threading
from unittest.mock import MagicMock

import pytest

from src.audio import ReconnectSupervisor
from src.diagnostics import RuntimeLog


class TestReconnectSupervisor:
    """Backoff doubles after a pass with attempts, resets after a quiet one; start/stop join."""

    def test_backoff_doubles_to_max_and_resets(self) -> None:
        """2 -> 4 -> 8 -> 16 -> 30 -> 30 while passes attempt; back to 2 after a quiet pass."""
        try:
            results = [1, 1, 1, 1, 1, 1, 0, 1]
            sup = ReconnectSupervisor(lambda: results.pop(0), 2.0, 30.0)
            waits = [sup.m_tick() for _ in range(8)]
            assert waits == [4.0, 8.0, 16.0, 30.0, 30.0, 30.0, 2.0, 4.0]
        except Exception:
            raise
        finally:
            pass

    def test_failing_pass_backs_off(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A raising pass is treated as failing, never kills the supervisor."""
        try:

            def raise_error() -> int:
                """Raise RuntimeError to simulate a failing reconnect pass."""
                raise RuntimeError("boom")

            supervisor = ReconnectSupervisor(raise_error, 2.0, 30.0)
            log_error = MagicMock()
            monkeypatch.setattr(RuntimeLog, "s_Error", log_error)
            assert supervisor.m_tick() == 4.0
            assert supervisor.m_tick() == 8.0
            log_error.assert_called_once()  # said once, not every two seconds
            assert str(log_error.call_args.kwargs["exc"]) == "boom"
        except Exception:
            raise
        finally:
            pass

    def test_thread_runs_passes_and_stops(self) -> None:
        """The daemon thread runs passes at the base interval; m_stop joins within the timeout."""
        try:
            calls = threading.Event()
            count = [0]

            def retry_pass() -> int:
                """Count invocations and signal after the third call."""
                count[0] += 1
                if count[0] >= 3:
                    calls.set()
                return 0

            supervisor = ReconnectSupervisor(retry_pass, 0.01, 0.05)
            assert supervisor.m_start()
            assert supervisor.m_is_running()
            assert calls.wait(2.0)
            assert supervisor.m_stop(2.0)
            assert not supervisor.m_is_running()
        except Exception:
            raise
        finally:
            pass
