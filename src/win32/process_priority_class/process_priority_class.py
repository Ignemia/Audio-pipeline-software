"""Windows priority class of this process: its rank among all running programs."""

import ctypes
import sys


class ProcessPriorityClass:
    """Reads and sets the class; both calls fail on other systems."""

    NORMAL: int = 0x20
    HIGH: int = 0x80  # never Realtime (0x100): that could freeze the desktop
    UNKNOWN: int = 0

    @staticmethod
    def s_Get() -> int:
        """Call GetPriorityClass; UNKNOWN is failure."""
        try:
            if sys.platform != "win32":
                return ProcessPriorityClass.UNKNOWN
            kernel = ctypes.WinDLL("kernel32")
            kernel.GetCurrentProcess.restype = ctypes.c_void_p
            kernel.GetPriorityClass.argtypes = [ctypes.c_void_p]
            kernel.GetPriorityClass.restype = ctypes.c_ulong
            return int(kernel.GetPriorityClass(kernel.GetCurrentProcess()))
        except Exception:
            return ProcessPriorityClass.UNKNOWN
        finally:
            pass

    @staticmethod
    def s_Set(priority_class: int) -> bool:
        """Call SetPriorityClass."""
        try:
            if sys.platform != "win32":
                return False
            kernel = ctypes.WinDLL("kernel32")
            kernel.GetCurrentProcess.restype = ctypes.c_void_p
            kernel.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
            return bool(kernel.SetPriorityClass(kernel.GetCurrentProcess(), priority_class))
        except Exception:
            return False
        finally:
            pass
