"""An open handle to another process."""

import ctypes
import sys
from types import TracebackType
from typing import Any, Literal


class ProcessHandle:
    """Opened on creation; use it in a with block or call m_close."""

    ACCESS_QUERY_LIMITED: int = 0x1000
    ACCESS_SET_AND_QUERY: int = 0x0600
    ACCESS_SYNCHRONIZE: int = 0x00100000
    ERROR_ACCESS_DENIED: int = 5
    STILL_ACTIVE: int = 259
    PATH_CAPACITY: int = 1024

    def __init__(self, pid: int, access: int = ACCESS_QUERY_LIMITED) -> None:
        """A process that is gone or protected leaves the handle closed."""
        try:
            self.__m_kernel: Any = None
            self.__m_value: int | None = None
            self.__m_is_refused: bool = False
            if sys.platform != "win32" or pid <= 0:
                return
            self.__m_kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            self.__m_kernel.OpenProcess.restype = ctypes.c_void_p
            self.__m_kernel.OpenProcess.argtypes = [ctypes.c_uint, ctypes.c_int, ctypes.c_uint]
            self.__m_value = self.__m_kernel.OpenProcess(access, 0, pid)
            if not self.__m_value:
                self.__m_is_refused = ctypes.get_last_error() == self.ERROR_ACCESS_DENIED
        except Exception as exc:
            raise RuntimeError("Failed to initialize ProcessHandle") from exc
        finally:
            pass

    def m_get_value(self) -> int | None:
        """Return the raw handle for another Windows call, or None."""
        try:
            return self.__m_value or None
        except Exception:
            return None
        finally:
            pass

    def m_is_running(self) -> bool:
        """Return True while the process runs; a protected one counts as running."""
        try:
            if not self.__m_value:
                return self.__m_is_refused
            code = ctypes.c_ulong(0)
            handle = ctypes.c_void_p(self.__m_value)
            known = self.__m_kernel.GetExitCodeProcess(handle, ctypes.byref(code))
            return bool(known) and code.value == self.STILL_ACTIVE
        except Exception:
            return False
        finally:
            pass

    def m_get_program_name(self) -> str:
        """Return the lower-case file name of the program, or nothing."""
        try:
            if not self.__m_value:
                return ""
            size = ctypes.c_ulong(self.PATH_CAPACITY)
            path = ctypes.create_unicode_buffer(size.value)
            handle = ctypes.c_void_p(self.__m_value)
            self.__m_kernel.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(size))
            return path.value.rsplit("\\", 1)[-1].lower()
        except Exception:
            return ""
        finally:
            pass

    def m_get_start_time(self) -> int:
        """Return when the process started (in 100 ns, from 1601); 0 when Windows does not say.

        With the process id it names one process for good: the id alone is used again.
        """
        try:
            if not self.__m_value:
                return 0
            started, unused = ctypes.c_uint64(0), ctypes.c_uint64(0)
            handle, ignored = ctypes.c_void_p(self.__m_value), ctypes.byref(unused)
            is_known = self.__m_kernel.GetProcessTimes(
                handle, ctypes.byref(started), ignored, ignored, ignored
            )
            return started.value if is_known else 0
        except Exception:
            return 0
        finally:
            pass

    def m_close(self) -> bool:
        """Release the handle (idempotent)."""
        try:
            value, self.__m_value = self.__m_value, None
            return bool(value) and bool(self.__m_kernel.CloseHandle(ctypes.c_void_p(value)))
        except Exception:
            return False
        finally:
            pass

    def __enter__(self) -> "ProcessHandle":
        """Return the handle opened on creation."""
        try:
            return self
        except Exception as exc:
            raise RuntimeError("ProcessHandle enter failed") from exc
        finally:
            pass

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> Literal[False]:
        """Release the handle; errors of the block are not hidden."""
        try:
            self.m_close()
            return False
        except Exception:
            return False
        finally:
            pass
