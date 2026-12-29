"""Keeps Windows from slowing this process down while its window is hidden."""

import ctypes
import sys
from collections.abc import Callable

from src.dsp_core import ServiceResult, StatusCode


class ProcessPowerThrottling:
    """Windows 11 may ignore the 1 ms timer of a hidden program; call m_forbid once at start."""

    PROCESS_POWER_THROTTLING: int = 4  # which information SetProcessInformation gets
    STATE_VERSION: int = 1
    EXECUTION_SPEED: int = 0x1
    IGNORE_TIMER_RESOLUTION: int = 0x4  # unknown to Windows 10, which never ignores the timer
    MSG_REFUSED: str = "Windows may slow the app's timers while its window is hidden"

    def __init__(self, setter: Callable[[int], bool] | None = None) -> None:
        """setter replaces the Windows call in tests."""
        try:
            self.__m_set: Callable[[int], bool] = setter or ProcessPowerThrottling.s_WindowsForbid
        except Exception as exc:
            raise RuntimeError("Failed to initialize ProcessPowerThrottling") from exc
        finally:
            pass

    @staticmethod
    def s_WindowsForbid(measures: int) -> bool:
        """Call SetProcessInformation: Windows never uses these measures on this process.

        True on other systems, where there is nothing to forbid.
        """
        try:
            if sys.platform != "win32":
                return True
            kernel = ctypes.WinDLL("kernel32")
            kernel.GetCurrentProcess.restype = ctypes.c_void_p
            call = kernel.SetProcessInformation
            call.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong]
            # PROCESS_POWER_THROTTLING_STATE: version, what the app decides itself, what is on
            state = (ctypes.c_ulong * 3)(ProcessPowerThrottling.STATE_VERSION, measures, 0)
            return bool(
                call(
                    kernel.GetCurrentProcess(),
                    ProcessPowerThrottling.PROCESS_POWER_THROTTLING,
                    state,
                    ctypes.sizeof(state),
                )
            )
        except Exception:
            return False
        finally:
            pass

    def m_forbid(self) -> ServiceResult[bool]:
        """Keep the timers and the processor speed; an error when Windows takes neither."""
        try:
            wanted = self.EXECUTION_SPEED | self.IGNORE_TIMER_RESOLUTION
            if self.__m_set(wanted) or self.__m_set(self.EXECUTION_SPEED):
                return ServiceResult.s_Ok(True, "")
            return ServiceResult.s_Err(self.MSG_REFUSED, StatusCode.ERROR, False)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass
