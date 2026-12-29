"""Asks the operating system to let this process run in time."""

from src.app.process_priority import ProcessPriority
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.win32 import ProcessPowerThrottling


class RealTimePreparer:
    """Used once at the start, before the sound; the app also runs when the system refuses."""

    def __init__(
        self,
        throttling: ProcessPowerThrottling | None = None,
        priority: ProcessPriority | None = None,
    ) -> None:
        """Both are replaced in tests."""
        try:
            self.__m_throttling: ProcessPowerThrottling = throttling or ProcessPowerThrottling()
            self.__m_priority: ProcessPriority = priority or ProcessPriority()
        except Exception as exc:
            raise RuntimeError("Failed to initialize RealTimePreparer") from exc
        finally:
            pass

    def m_prepare(self) -> bool:
        """Keep the timers exact and raise the priority; each refusal is logged once.

        False when the system refused one of them.
        """
        try:
            results = (self.__m_throttling.m_forbid(), self.__m_priority.m_raise())
            for result in results:
                if result.m_is_err():  # as DEBUG, which the log keeps without --dev too
                    RuntimeLog.s_Debug(result.m_get_message(), RuntimeEventCategory.LIFECYCLE)
                elif result.m_get_message():
                    RuntimeLog.s_Info(result.m_get_message(), RuntimeEventCategory.LIFECYCLE)
            return all(result.m_is_ok() for result in results)
        except Exception:
            return False
        finally:
            pass
