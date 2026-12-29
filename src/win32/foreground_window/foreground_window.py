"""The window the user has in front: its program, its class and whether it fills the screen."""

import ctypes
import os
import sys
from ctypes import wintypes


class ForegroundWindow:
    """One window of another process, as it was in front when s_Find looked."""

    MONITOR_NEAREST: int = 2
    STYLE_INDEX: int = -16
    STYLE_CAPTION: int = 0x00C00000
    CLASS_NAME_CHARS: int = 256

    def __init__(self, window: int, process_id: int) -> None:
        """window is the Windows handle, process_id the program that owns it."""
        try:
            self.__m_window: int = window
            self.__m_process_id: int = process_id
        except Exception as exc:
            raise RuntimeError("Failed to initialize ForegroundWindow") from exc
        finally:
            pass

    @staticmethod
    def s_Find() -> "ForegroundWindow | None":
        """Return the window in front; None for none, our own or off Windows."""
        try:
            if sys.platform != "win32":
                return None
            user = ctypes.WinDLL("user32")
            user.GetForegroundWindow.restype = ctypes.c_void_p
            window = user.GetForegroundWindow()
            if not window:
                return None
            pid = ctypes.c_ulong(0)
            user.GetWindowThreadProcessId(ctypes.c_void_p(window), ctypes.byref(pid))
            if pid.value in (0, os.getpid()):
                return None
            return ForegroundWindow(int(window), pid.value)
        except Exception:
            return None
        finally:
            pass

    def m_get_process_id(self) -> int:
        """Return the id of the process that owns the window."""
        try:
            return self.__m_process_id
        except Exception:
            return 0
        finally:
            pass

    def m_get_class_name(self) -> str:
        """Return the window class name; empty when Windows does not say."""
        try:
            if sys.platform != "win32":
                return ""
            name = ctypes.create_unicode_buffer(self.CLASS_NAME_CHARS)
            ctypes.WinDLL("user32").GetClassNameW(
                ctypes.c_void_p(self.__m_window), name, self.CLASS_NAME_CHARS
            )
            return name.value
        except Exception:
            return ""
        finally:
            pass

    def m_is_covering_screen(self) -> bool:
        """Return True for a borderless window as large as its screen."""
        try:
            if sys.platform != "win32":
                return False
            user = ctypes.WinDLL("user32")
            user.MonitorFromWindow.restype = ctypes.c_void_p
            window = ctypes.c_void_p(self.__m_window)
            style = user.GetWindowLongW(window, self.STYLE_INDEX)
            if style & self.STYLE_CAPTION == self.STYLE_CAPTION:
                return False
            area = wintypes.RECT()
            # MONITORINFO: size, monitor RECT, work RECT, flags
            info = (ctypes.c_long * 10)()
            info[0] = ctypes.sizeof(info)
            screen = wintypes.RECT.from_buffer(info, ctypes.sizeof(ctypes.c_long))  # monitor RECT
            monitor = user.MonitorFromWindow(window, self.MONITOR_NEAREST)
            if not user.GetWindowRect(window, ctypes.byref(area)):
                return False
            if not user.GetMonitorInfoW(ctypes.c_void_p(monitor), ctypes.byref(info)):
                return False
            covers_left_top = area.left <= screen.left and area.top <= screen.top
            return covers_left_top and area.right >= screen.right and area.bottom >= screen.bottom
        except Exception:
            return False
        finally:
            pass
