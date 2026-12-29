"""The app asks the system to run it in time, and goes on when the system refuses."""

import sys
from pathlib import Path

import pytest

from src.app import ProcessPriority, RealTimePreparer
from src.diagnostics import RuntimeLog
from src.win32 import ProcessPowerThrottling, ProcessPriorityClass

IS_WINDOWS = sys.platform == "win32"


class TestRealTimePreparer:
    """The calls to the system are replaced."""

    @pytest.mark.parametrize("is_timer_kept", [True, False])
    @pytest.mark.parametrize("is_raised", [True, False])
    def test_a_refusal_is_logged_once(
        self, is_timer_kept: bool, is_raised: bool, tmp_path: Path
    ) -> None:
        """Also without --dev, so a report of clicks shows it."""
        try:
            RuntimeLog.s_Configure(False, tmp_path / "logs", run_stamp="s")
            levels = [ProcessPriorityClass.NORMAL if IS_WINDOWS else ProcessPriority.NICE_NORMAL]
            preparer = RealTimePreparer(
                ProcessPowerThrottling(lambda _measures: is_timer_kept),
                ProcessPriority(
                    lambda: levels[-1], lambda level: is_raised and levels.append(level) is None
                ),
            )
            assert preparer.m_prepare() is (is_timer_kept and is_raised)
            RuntimeLog.s_Flush()
            log = tmp_path / "logs" / "run-s.log"
            text = log.read_text(encoding="utf-8") if log.is_file() else ""
            assert text.count(ProcessPowerThrottling.MSG_REFUSED) == (0 if is_timer_kept else 1)
            assert text.count(ProcessPriority.MSG_REFUSED) == (0 if is_raised else 1)
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()
