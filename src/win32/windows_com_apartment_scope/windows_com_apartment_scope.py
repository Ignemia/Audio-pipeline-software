"""Thread-scoped RAII guard managing Windows COM CoInitializeEx / CoUninitialize."""

import ctypes
import sys
from types import TracebackType
from typing import Literal

from src.win32.com_guard_constants import ComGuardConstants


class WindowsComApartmentScope:
    """Thread-scoped RAII guard that initializes and uninitializes Windows COM safely."""

    def __init__(self, coinit_flags: int = ComGuardConstants.COINIT_MULTITHREADED) -> None:
        """Store desired COINIT concurrency flags for the current thread scope."""
        try:
            self.__m_coinit_flags: int = coinit_flags
            self.__m_should_uninit: bool = False
            self.__m_last_hr: int = ComGuardConstants.S_OK_HRESULT
            self.__m_changed_mode: bool = False
        except Exception as exc:
            raise RuntimeError("Failed to initialize WindowsComApartmentScope") from exc
        finally:
            pass

    def m_initialize(self) -> bool:
        """Initialize COM on the calling thread; returns True when CoUninitialize is owned."""
        try:
            if not sys.platform.startswith("win"):
                self.__m_should_uninit = False
                self.__m_last_hr = ComGuardConstants.S_OK_HRESULT
                self.__m_changed_mode = False
                return False
            ole32 = ctypes.windll.ole32
            ole32.CoInitializeEx.restype = ctypes.c_long
            com_result = int(ole32.CoInitializeEx(None, self.__m_coinit_flags))
            self.__m_last_hr = com_result
            if com_result in (
                ComGuardConstants.S_OK_HRESULT,
                ComGuardConstants.S_FALSE_HRESULT,
            ):
                self.__m_should_uninit = True
                self.__m_changed_mode = False
                return True
            if com_result == ComGuardConstants.RPC_E_CHANGED_MODE_HRESULT:
                self.__m_should_uninit = False
                self.__m_changed_mode = True
                return False
            self.__m_should_uninit = False
            self.__m_changed_mode = False
            return False
        except Exception:
            self.__m_should_uninit = False
            return False
        finally:
            pass

    def m_uninitialize(self) -> bool:
        """Release COM apartment count only when this scope obtained ownership."""
        try:
            if not self.__m_should_uninit:
                return False
            self.__m_should_uninit = False
            if not sys.platform.startswith("win"):
                return False
            ctypes.windll.ole32.CoUninitialize()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_initialized(self) -> bool:
        """Return True if this scope currently owns a CoInitializeEx reference."""
        try:
            return self.__m_should_uninit
        except Exception:
            return False
        finally:
            pass

    def m_get_last_hr(self) -> int:
        """Return last CoInitializeEx HRESULT observed by this scope."""
        try:
            return self.__m_last_hr
        except Exception:
            return ComGuardConstants.S_OK_HRESULT
        finally:
            pass

    def m_did_change_mode(self) -> bool:
        """Return True if COM was already initialized with a different concurrency model."""
        try:
            return self.__m_changed_mode
        except Exception:
            return False
        finally:
            pass

    def m_enter_apartment(self) -> bool:
        """Acquire thread COM apartment (returns True on S_OK, S_FALSE, or changed mode)."""
        try:
            self.m_initialize()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_leave_apartment(self) -> bool:
        """Release owned thread COM apartment cleanly."""
        try:
            self.m_uninitialize()
            return True
        except Exception:
            return False
        finally:
            pass

    def __enter__(self) -> "WindowsComApartmentScope":
        """Enter context manager and initialize thread COM state."""
        try:
            self.m_initialize()
            return self
        except Exception as exc:
            raise RuntimeError("WindowsComApartmentScope enter failed") from exc
        finally:
            pass

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> Literal[False]:
        """Exit context manager and release owned COM state without suppressing errors."""
        try:
            self.m_uninitialize()
            return False
        except Exception:
            return False
        finally:
            pass
