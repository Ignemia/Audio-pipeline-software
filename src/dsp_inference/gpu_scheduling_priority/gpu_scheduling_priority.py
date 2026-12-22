"""Windows GPU scheduling class of a process: who goes first when the card is busy."""

import ctypes
import sys
from collections.abc import Callable

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference.inference_constants import InferenceConstants as C


class GpuSchedulingPriority:
    """High or Normal, never Realtime (that could freeze the desktop)."""

    LEVEL_NORMAL: int = 2
    LEVEL_HIGH: int = 4
    LEVEL_UNKNOWN: int = -1
    THIS_PROCESS: int = -1
    ACCESS_SET_AND_QUERY: int = 0x0600

    def __init__(
        self,
        setter: Callable[[int, int], int] | None = None,
        getter: Callable[[int], int] | None = None,
    ) -> None:
        """setter and getter replace the Windows calls in tests."""
        try:
            self.__m_set: Callable[[int, int], int] = setter or GpuSchedulingPriority.s_WindowsSet
            self.__m_get: Callable[[int], int] = getter or GpuSchedulingPriority.s_WindowsGet
        except Exception as exc:
            raise RuntimeError("Failed to initialize GpuSchedulingPriority") from exc
        finally:
            pass

    @staticmethod
    def s_WindowsSet(handle: int, level: int) -> int:
        """Call D3DKMTSetProcessSchedulingPriorityClass; 0 is success."""
        try:
            if sys.platform != "win32":
                return -1
            call = ctypes.WinDLL("gdi32").D3DKMTSetProcessSchedulingPriorityClass
            call.argtypes = [ctypes.c_void_p, ctypes.c_int]
            return int(call(ctypes.c_void_p(handle), level))
        except Exception:
            return -1
        finally:
            pass

    @staticmethod
    def s_WindowsGet(handle: int) -> int:
        """Call D3DKMTGetProcessSchedulingPriorityClass."""
        try:
            if sys.platform != "win32":
                return GpuSchedulingPriority.LEVEL_UNKNOWN
            level = ctypes.c_int(GpuSchedulingPriority.LEVEL_UNKNOWN)
            call = ctypes.WinDLL("gdi32").D3DKMTGetProcessSchedulingPriorityClass
            call.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
            status = int(call(ctypes.c_void_p(handle), ctypes.byref(level)))
            return level.value if status == 0 else GpuSchedulingPriority.LEVEL_UNKNOWN
        except Exception:
            return GpuSchedulingPriority.LEVEL_UNKNOWN
        finally:
            pass

    @staticmethod
    def s_OpenProcess(pid: int) -> int | None:
        """Return a handle that may change the priority of another process, or None."""
        try:
            if sys.platform != "win32" or pid <= 0:
                return None
            kernel = ctypes.WinDLL("kernel32")
            kernel.OpenProcess.restype = ctypes.c_void_p
            return kernel.OpenProcess(GpuSchedulingPriority.ACCESS_SET_AND_QUERY, False, pid)
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_CloseProcess(handle: int) -> bool:
        """Release a handle from s_OpenProcess."""
        try:
            if sys.platform != "win32":
                return False
            return bool(ctypes.WinDLL("kernel32").CloseHandle(ctypes.c_void_p(handle)))
        except Exception:
            return False
        finally:
            pass

    def m_apply(self, enabled: bool, process_handle: int | None = None) -> ServiceResult[bool]:
        """Set High or Normal and confirm it by reading it back; None is this process."""
        try:
            handle = self.THIS_PROCESS if process_handle is None else process_handle
            level = self.LEVEL_HIGH if enabled else self.LEVEL_NORMAL
            if self.__m_set(handle, level) == 0 and self.__m_get(handle) == level:
                return ServiceResult.s_Ok(enabled, "")
            return ServiceResult.s_Err(C.MSG_PRIORITY_REFUSED, StatusCode.ERROR, False)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_get_level(self, process_handle: int | None = None) -> int:
        """Return the class Windows reports."""
        try:
            return self.__m_get(self.THIS_PROCESS if process_handle is None else process_handle)
        except Exception:
            return GpuSchedulingPriority.LEVEL_UNKNOWN
        finally:
            pass
