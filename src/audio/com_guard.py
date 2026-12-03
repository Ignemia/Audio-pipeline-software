"""Windows COM apartment guard ensuring worker threads can safely use PortAudio WASAPI/WDM-KS."""

import ctypes
import sys
from typing import Literal


class ComGuardConstants:
    """Platform identifier, COM threading flags, and HRESULT status codes."""

    PLATFORM_WIN32: str = "win32"
    COINIT_MULTITHREADED: int = 0x0
    HRESULT_S_OK: int = 0
    HRESULT_S_FALSE: int = 1
    HRESULT_RPC_E_CHANGED_MODE_SIGNED: int = -2147417850
    HRESULT_RPC_E_CHANGED_MODE_UNSIGNED: int = 0x80010106


class WindowsComApartmentScope:
    """RAII context manager initializing COM MTA on Windows worker threads around PortAudio calls."""

    def __init__(self) -> None:
        self._needs_uninit: bool = False
        self._entered: bool = False

    def enter_apartment(self) -> bool:
        """Initialize COM on the calling thread when running on Windows."""
        self._entered = True
        self._needs_uninit = False
        if sys.platform != ComGuardConstants.PLATFORM_WIN32:
            return True

        try:
            hr = int(
                ctypes.windll.ole32.CoInitializeEx(
                    None,
                    ComGuardConstants.COINIT_MULTITHREADED,
                )
            )
            if hr in (ComGuardConstants.HRESULT_S_OK, ComGuardConstants.HRESULT_S_FALSE):
                self._needs_uninit = True
                return True
            if hr in (
                ComGuardConstants.HRESULT_RPC_E_CHANGED_MODE_SIGNED,
                ComGuardConstants.HRESULT_RPC_E_CHANGED_MODE_UNSIGNED,
            ):
                # Thread already initialized with an explicit COM apartment (e.g., STA); safe to continue.
                return True
            return True
        except Exception:
            return False

    def leave_apartment(self) -> bool:
        """Balance CoInitializeEx with CoUninitialize only if this scope initialized it."""
        if (
            self._needs_uninit
            and sys.platform == ComGuardConstants.PLATFORM_WIN32
        ):
            try:
                ctypes.windll.ole32.CoUninitialize()
            except Exception:
                self._needs_uninit = False
                return False
            self._needs_uninit = False
        self._entered = False
        return True

    def __enter__(self) -> "WindowsComApartmentScope":
        """Enter COM apartment scope."""
        self.enter_apartment()
        return self

    def __exit__(self, _exc_type: object, _exc_val: object, _exc_tb: object) -> Literal[False]:
        """Leave COM apartment scope cleanly without suppressing caller exceptions."""
        self.leave_apartment()
        return False


__all__ = [
    "ComGuardConstants",
    "WindowsComApartmentScope",
]
