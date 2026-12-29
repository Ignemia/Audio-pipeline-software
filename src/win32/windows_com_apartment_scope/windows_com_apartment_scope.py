"""Thread-scoped RAII guard managing Windows COM CoInitializeEx / CoUninitialize."""

import ctypes
import sys
from types import TracebackType
from typing import Literal

from src.dsp_core import DspLog
from src.win32.com_guard_constants import ComGuardConstants
from src.win32.windows_com_apartment_scope.enums import ComApartmentResult


class WindowsComApartmentScope:
    """Thread-scoped RAII guard that initializes and uninitializes Windows COM safely."""

    def __init__(self) -> None:
        """Start without a COM reference on the current thread scope."""
        try:
            self.__m_should_uninit: bool = False
        except Exception as exc:
            raise RuntimeError("Failed to initialize WindowsComApartmentScope") from exc
        finally:
            pass

    def m_initialize(self) -> ComApartmentResult:
        """Initialize multithreaded COM on the calling thread; log a real failure."""
        try:
            self.__m_should_uninit = False
            if not sys.platform.startswith("win"):
                return ComApartmentResult.NOT_WINDOWS
            ole32 = ctypes.windll.ole32
            ole32.CoInitializeEx.restype = ctypes.c_long
            com_result = int(
                ole32.CoInitializeEx(None, ComGuardConstants.COINIT_MULTITHREADED)
            )
            if com_result in (
                ComGuardConstants.S_OK_HRESULT,
                ComGuardConstants.S_FALSE_HRESULT,
            ):
                self.__m_should_uninit = True
                return ComApartmentResult.OWNED
            if com_result == ComGuardConstants.RPC_E_CHANGED_MODE_HRESULT:
                return ComApartmentResult.ALREADY_OTHER_MODE
            DspLog.s_Warning(
                ComGuardConstants.MSG_INIT_FAILED,
                ComGuardConstants.LOG_COMPONENT,
                hresult=f"0x{com_result & ComGuardConstants.HRESULT_MASK:08X}",
            )
            return ComApartmentResult.FAILED
        except Exception as exc:
            self.__m_should_uninit = False
            DspLog.s_Warning(
                ComGuardConstants.MSG_INIT_FAILED,
                ComGuardConstants.LOG_COMPONENT,
                error=str(exc),
            )
            return ComApartmentResult.FAILED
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
