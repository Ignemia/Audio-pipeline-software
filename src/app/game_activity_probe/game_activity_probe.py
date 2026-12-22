"""Windows check for a running game: full-screen programs and Steam's own record."""

import ctypes
import os
import sys

from src.app.game_warning_constants import GameWarningConstants as C


class GameActivityProbe:
    """Finds a game once, then follows its process, so Alt+Tab does not end the session."""

    ACCESS_QUERY_LIMITED: int = 0x1000
    ERROR_ACCESS_DENIED: int = 5
    STILL_ACTIVE: int = 259
    MONITOR_NEAREST: int = 2
    STYLE_INDEX: int = -16
    STYLE_CAPTION: int = 0x00C00000
    PATH_CAPACITY: int = 1024

    def __init__(self) -> None:
        """Start without a known game."""
        try:
            self.__m_game_pid: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize GameActivityProbe") from exc
        finally:
            pass

    def m_is_game_running(self) -> bool:
        """Return True while a game runs."""
        try:
            if sys.platform != "win32":
                return False
            if self.__m_game_pid and self.s_IsAlive(self.__m_game_pid):
                return True
            self.__m_game_pid = self.s_FindFullScreenProcess()
            return self.__m_game_pid != 0 or self.s_IsSteamGameRunning()
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_IsAlive(pid: int) -> bool:
        """Return True while the process runs; a protected one counts as running."""
        try:
            if sys.platform != "win32":
                return False
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel.OpenProcess.restype = ctypes.c_void_p
            handle = kernel.OpenProcess(GameActivityProbe.ACCESS_QUERY_LIMITED, False, pid)
            if not handle:
                return ctypes.get_last_error() == GameActivityProbe.ERROR_ACCESS_DENIED
            code = ctypes.c_ulong(0)
            known = kernel.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(code))
            kernel.CloseHandle(ctypes.c_void_p(handle))
            return bool(known) and code.value == GameActivityProbe.STILL_ACTIVE
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_GetProgramName(pid: int) -> str:
        """Return the lower-case file name of a process, or nothing."""
        try:
            if sys.platform != "win32":
                return ""
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel.OpenProcess.restype = ctypes.c_void_p
            handle = kernel.OpenProcess(GameActivityProbe.ACCESS_QUERY_LIMITED, False, pid)
            if not handle:
                return ""
            size = ctypes.c_ulong(GameActivityProbe.PATH_CAPACITY)
            path = ctypes.create_unicode_buffer(size.value)
            kernel.QueryFullProcessImageNameW(ctypes.c_void_p(handle), 0, path, ctypes.byref(size))
            kernel.CloseHandle(ctypes.c_void_p(handle))
            return path.value.rsplit("\\", 1)[-1].lower()
        except Exception:
            return ""
        finally:
            pass

    @staticmethod
    def s_CoversMonitor(window: int) -> bool:
        """Return True for a borderless window as large as its screen."""
        try:
            if sys.platform != "win32":
                return False
            user = ctypes.WinDLL("user32")
            user.MonitorFromWindow.restype = ctypes.c_void_p
            style = user.GetWindowLongW(ctypes.c_void_p(window), GameActivityProbe.STYLE_INDEX)
            if style & GameActivityProbe.STYLE_CAPTION == GameActivityProbe.STYLE_CAPTION:
                return False
            area = (ctypes.c_long * 4)()
            info = (ctypes.c_long * 10)()  # MONITORINFO: size, monitor, work area, flags
            info[0] = ctypes.sizeof(info)
            monitor = user.MonitorFromWindow(
                ctypes.c_void_p(window), GameActivityProbe.MONITOR_NEAREST
            )
            if not user.GetWindowRect(ctypes.c_void_p(window), ctypes.byref(area)):
                return False
            if not user.GetMonitorInfoW(ctypes.c_void_p(monitor), ctypes.byref(info)):
                return False
            left, top, right, bottom = info[1], info[2], info[3], info[4]
            return area[0] <= left and area[1] <= top and area[2] >= right and area[3] >= bottom
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_FindFullScreenProcess() -> int:
        """Return the process id of a full-screen game in front, or 0."""
        try:
            if sys.platform != "win32":
                return 0
            user = ctypes.WinDLL("user32")
            user.GetForegroundWindow.restype = ctypes.c_void_p
            window = user.GetForegroundWindow()
            if not window:
                return 0
            pid = ctypes.c_ulong(0)
            user.GetWindowThreadProcessId(ctypes.c_void_p(window), ctypes.byref(pid))
            if pid.value in (0, os.getpid()):
                return 0
            state = ctypes.c_int(0)
            asked = ctypes.WinDLL("shell32").SHQueryUserNotificationState(ctypes.byref(state))
            if asked == 0 and state.value == C.NOTIFY_D3D_FULL_SCREEN:
                return pid.value
            name = ctypes.create_unicode_buffer(256)
            user.GetClassNameW(ctypes.c_void_p(window), name, 256)
            if name.value.lower() in C.IGNORED_WINDOW_CLASSES:
                return 0
            if not GameActivityProbe.s_CoversMonitor(int(window)):
                return 0
            ignored = GameActivityProbe.s_GetProgramName(pid.value) in C.IGNORED_PROGRAMS
            return 0 if ignored else pid.value
        except Exception:
            return 0
        finally:
            pass

    @staticmethod
    def s_IsSteamGameRunning() -> bool:
        """Return True when Steam says one of its games runs (also in a window)."""
        try:
            if sys.platform != "win32":
                return False
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, C.STEAM_KEY) as key:
                app_id = int(winreg.QueryValueEx(key, C.STEAM_VALUE)[0])
            return app_id != 0 and app_id not in C.STEAM_IGNORED_APPS
        except Exception:
            return False
        finally:
            pass
