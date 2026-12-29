"""A Windows event: shared by two processes by name, or private without one."""

import ctypes
import sys
from typing import Any


class NamedEvent:
    """Auto-reset event; closed on other systems, after m_close and when there is none to open."""

    ACCESS_ALL: int = 0x001F0003
    WAIT_SIGNALLED: int = 0
    WAIT_FAILED: int = 0xFFFFFFFF
    INFINITE: int = 0xFFFFFFFF

    def __init__(self, name: str = "", create: bool = False) -> None:
        """create makes the event (unnamed without a name); else the named one is opened."""
        try:
            self.__m_kernel: Any = None
            self.__m_value: int | None = None
            if sys.platform != "win32" or not (name or create):
                return
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            handle = ctypes.c_void_p
            kernel.CreateEventW.restype = handle
            kernel.CreateEventW.argtypes = [handle, ctypes.c_int, ctypes.c_int, ctypes.c_wchar_p]
            kernel.OpenEventW.restype = handle
            kernel.OpenEventW.argtypes = [ctypes.c_uint, ctypes.c_int, ctypes.c_wchar_p]
            kernel.SetEvent.argtypes = [handle]
            kernel.CloseHandle.argtypes = [handle]
            kernel.WaitForSingleObject.argtypes = [handle, ctypes.c_uint]
            kernel.WaitForMultipleObjects.argtypes = [
                ctypes.c_uint,
                ctypes.POINTER(handle),
                ctypes.c_int,
                ctypes.c_uint,
            ]
            self.__m_kernel = kernel
            if create:
                self.__m_value = kernel.CreateEventW(None, 0, 0, name or None)
            else:
                self.__m_value = kernel.OpenEventW(self.ACCESS_ALL, 0, name)
        except Exception as exc:
            raise RuntimeError("Failed to initialize NamedEvent") from exc
        finally:
            pass

    def m_is_open(self) -> bool:
        """Return True while there is a handle."""
        try:
            return bool(self.__m_value)
        except Exception:
            return False
        finally:
            pass

    def m_get_handle(self) -> int:
        """Return the Windows handle for calls that signal the event; 0 when closed."""
        try:
            return self.__m_value or 0
        except Exception:
            return 0
        finally:
            pass

    def m_set(self) -> bool:
        """Wake whoever waits for the event."""
        try:
            return bool(self.__m_value) and bool(self.__m_kernel.SetEvent(self.__m_value))
        except Exception:
            return False
        finally:
            pass

    def m_wait(self, timeout_ms: int) -> int:
        """Wait for the event; WAIT_SIGNALLED, WAIT_FAILED or Windows' time-out code."""
        try:
            if not self.__m_value:
                return self.WAIT_FAILED
            return self.__m_kernel.WaitForSingleObject(self.__m_value, timeout_ms)
        except Exception:
            return self.WAIT_FAILED
        finally:
            pass

    def m_wait_or(self, other: int, timeout_ms: int = INFINITE) -> int:
        """Wait for this event or another handle; 0 for the event, 1 for the other one."""
        try:
            if not self.__m_value:
                return self.WAIT_FAILED
            handles = (ctypes.c_void_p * 2)(self.__m_value, other)
            return self.__m_kernel.WaitForMultipleObjects(2, handles, 0, timeout_ms)
        except Exception:
            return self.WAIT_FAILED
        finally:
            pass

    def m_close(self) -> bool:
        """Release the handle (idempotent)."""
        try:
            value, self.__m_value = self.__m_value, None
            return bool(value) and bool(self.__m_kernel.CloseHandle(value))
        except Exception:
            return False
        finally:
            pass
