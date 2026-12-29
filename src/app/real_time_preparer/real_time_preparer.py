"""Asks the operating system to let this process run in time."""

from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.win32 import ProcessPowerThrottling


class RealTimePreparer:
    """Used once at the start, before the sound; the app also runs when the system refuses."""

    def __init__(self, throttling: ProcessPowerThrottling | None = None) -> None:
        """throttling is replaced in tests."""
        try:
            self.__m_throttling: ProcessPowerThrottling = throttling or ProcessPowerThrottling()
        except Exception as exc:
            raise RuntimeError("Failed to initialize RealTimePreparer") from exc
        finally:
            pass

    def m_prepare(self) -> bool:
        """Keep the timers exact; a refusal is logged once and False."""
        try:
            kept = self.__m_throttling.m_forbid()
            if kept.m_is_err():  # as DEBUG, which the log keeps without --dev too
                RuntimeLog.s_Debug(kept.m_get_message(), RuntimeEventCategory.LIFECYCLE)
            return kept.m_is_ok()
        except Exception:
            return False
        finally:
            pass
