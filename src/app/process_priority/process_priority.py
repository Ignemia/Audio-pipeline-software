"""Puts the app before other programs, so a game that fills the processor cannot stop its sound."""

import os
import sys
from collections.abc import Callable

from src.dsp_core import ServiceResult, StatusCode
from src.win32 import ProcessPriorityClass


class ProcessPriority:
    """High on Windows, a lower nice value elsewhere.

    The whole process, not only the sound: a web thread that waits for the processor can hold
    Python's interpreter lock, and then the sound waits with it (KD-068).
    """

    NICE_NORMAL: int = 0
    NICE_HIGH: int = -10  # needs a right that few accounts have
    MSG_REFUSED: str = "The system did not allow the app a higher priority than other programs"
    MSG_KEPT: str = "The app keeps the priority it was started with"

    def __init__(
        self,
        getter: Callable[[], int] | None = None,
        setter: Callable[[int], bool] | None = None,
    ) -> None:
        """getter and setter replace the calls to the system in tests."""
        try:
            self.__m_get: Callable[[], int] = getter or ProcessPriority.s_SystemGet
            self.__m_set: Callable[[int], bool] = setter or ProcessPriority.s_SystemSet
            is_windows = sys.platform == "win32"
            self.__m_normal: int = ProcessPriorityClass.NORMAL if is_windows else self.NICE_NORMAL
            self.__m_high: int = ProcessPriorityClass.HIGH if is_windows else self.NICE_HIGH
        except Exception as exc:
            raise RuntimeError("Failed to initialize ProcessPriority") from exc
        finally:
            pass

    @staticmethod
    def s_SystemGet() -> int:
        """Return the priority class (Windows) or the nice value."""
        try:
            if sys.platform != "win32":
                return os.getpriority(os.PRIO_PROCESS, 0)
            return ProcessPriorityClass.s_Get()
        except Exception as exc:
            raise RuntimeError(f"The priority of the app is unknown: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_SystemSet(level: int) -> bool:
        """Set the priority class (Windows) or the nice value; on Linux new threads take it over."""
        try:
            if sys.platform != "win32":
                os.setpriority(os.PRIO_PROCESS, 0, level)
                return True
            return ProcessPriorityClass.s_Set(level)
        except Exception:
            return False
        finally:
            pass

    def m_raise(self) -> ServiceResult[bool]:
        """Go from normal to high; data is False when whoever started the app chose another one.

        A copy of the app started low, as tests do it, stays low and behind a running game.
        """
        try:
            if self.__m_get() != self.__m_normal:
                return ServiceResult.s_Ok(False, self.MSG_KEPT)
            if self.__m_set(self.__m_high) and self.__m_get() == self.__m_high:
                return ServiceResult.s_Ok(True, "")
            return ServiceResult.s_Err(self.MSG_REFUSED, StatusCode.ERROR, False)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass
