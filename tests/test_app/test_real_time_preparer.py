"""The app asks the system to run it in time, and goes on when the system refuses."""

from pathlib import Path

import pytest

from src.app import RealTimePreparer
from src.diagnostics import RuntimeLog
from src.win32 import ProcessPowerThrottling


class TestRealTimePreparer:
    """The calls to the system are replaced."""

    @pytest.mark.parametrize("is_taken", [True, False])
    def test_a_refusal_is_logged_once(self, is_taken: bool, tmp_path: Path) -> None:
        """Also without --dev, so a report of clicks shows it."""
        try:
            RuntimeLog.s_Configure(False, tmp_path / "logs", run_stamp="s")
            throttling = ProcessPowerThrottling(lambda _measures: is_taken)
            assert RealTimePreparer(throttling).m_prepare() is is_taken
            RuntimeLog.s_Flush()
            log = tmp_path / "logs" / "run-s.log"
            text = log.read_text(encoding="utf-8") if log.is_file() else ""
            assert text.count(ProcessPowerThrottling.MSG_REFUSED) == (0 if is_taken else 1)
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()
