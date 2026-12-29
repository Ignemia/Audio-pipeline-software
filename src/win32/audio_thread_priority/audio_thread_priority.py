"""Windows thread class for audio work: a game that fills the processor cannot starve it."""

import ctypes
import sys
from collections.abc import Callable

from src.dsp_core import ServiceResult, StatusCode


class AudioThreadPriority:
    """Call both methods from the thread itself."""

    TASK: str = "Pro Audio"
    MSG_REFUSED: str = "Windows did not allow the audio priority"

    def __init__(
        self,
        setter: Callable[[str], int] | None = None,
        reverter: Callable[[int], bool] | None = None,
    ) -> None:
        """setter and reverter replace the Windows calls in tests."""
        try:
            self.__m_set: Callable[[str], int] = setter or AudioThreadPriority.s_WindowsSet
            self.__m_revert: Callable[[int], bool] = reverter or AudioThreadPriority.s_WindowsRevert
            self.__m_handle: int = 0
            self.__m_is_offered: bool = setter is not None or sys.platform == "win32"
        except Exception as exc:
            raise RuntimeError("Failed to initialize AudioThreadPriority") from exc
        finally:
            pass

    @staticmethod
    def s_WindowsSet(task: str) -> int:
        """Call AvSetMmThreadCharacteristicsW; 0 is failure."""
        try:
            if sys.platform != "win32":
                return 0
            call = ctypes.WinDLL("avrt").AvSetMmThreadCharacteristicsW
            call.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_ulong)]
            call.restype = ctypes.c_void_p
            index = ctypes.c_ulong(0)
            return int(call(task, ctypes.byref(index)) or 0)
        except Exception:
            return 0
        finally:
            pass

    @staticmethod
    def s_WindowsRevert(handle: int) -> bool:
        """Call AvRevertMmThreadCharacteristics."""
        try:
            if sys.platform != "win32":
                return False
            call = ctypes.WinDLL("avrt").AvRevertMmThreadCharacteristics
            call.argtypes = [ctypes.c_void_p]
            return bool(call(ctypes.c_void_p(handle)))
        except Exception:
            return False
        finally:
            pass

    def m_raise(self) -> ServiceResult[bool]:
        """Join the "Pro Audio" class; the thread works on normally when Windows refuses.

        Other systems have no such class: that is Ok(False), not an error.
        """
        try:
            if self.__m_handle == 0:
                self.__m_handle = self.__m_set(self.TASK)
            if self.__m_handle == 0 and not self.__m_is_offered:
                return ServiceResult.s_Ok(False, "")
            if self.__m_handle == 0:
                return ServiceResult.s_Err(self.MSG_REFUSED, StatusCode.ERROR, False)
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_restore(self) -> bool:
        """Leave the class again."""
        try:
            handle, self.__m_handle = self.__m_handle, 0
            return handle != 0 and self.__m_revert(handle)
        except Exception:
            return False
        finally:
            pass
