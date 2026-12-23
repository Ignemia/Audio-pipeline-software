"""Windows check for a running game: full-screen programs and Steam's own record."""

import ctypes
import os
import sys

from src.app.game_warning_constants import GameWarningConstants
from src.win32 import ProcessHandle


class GameActivityProbe:
    """Finds a game once, then follows its process, so Alt+Tab does not end the session."""

    MONITOR_NEAREST: int = 2
    STYLE_INDEX: int = -16
    STYLE_CAPTION: int = 0x00C00000

    def __init__(self) -> None:
        """Start without a known game."""
        try:
            self.__m_game_pid: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize GameActivityProbe") from exc
        finally:
            pass

    def m_check_for_game(self) -> bool:
        """Return True while a game runs; a full-screen one is remembered and followed."""
        try:
            if sys.platform != "win32":
                return False
            return self.__m_is_followed_game_alive() or self.__m_find_game()
        except Exception:
            return False
        finally:
            pass

    def __m_is_followed_game_alive(self) -> bool:
        """Return True while the remembered game process runs."""
        try:
            if not self.__m_game_pid:
                return False
            with ProcessHandle(self.__m_game_pid) as game:
                return game.m_is_running()
        except Exception as exc:
            raise OSError(f"Game process check failed: {exc}") from exc
        finally:
            pass

    def __m_find_game(self) -> bool:
        """Search for a game and remember a full-screen one; True when a game runs."""
        try:
            self.__m_game_pid = self.s_FindFullScreenProcess()
            return self.__m_game_pid != 0 or self.s_IsSteamGameRunning()
        except Exception as exc:
            raise OSError(f"Game search failed: {exc}") from exc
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
            # MONITORINFO: size, monitor RECT, work RECT, flags; a RECT is left, top, right, bottom
            info = (ctypes.c_long * 10)()
            info[0] = ctypes.sizeof(info)
            monitor = user.MonitorFromWindow(
                ctypes.c_void_p(window), GameActivityProbe.MONITOR_NEAREST
            )
            if not user.GetWindowRect(ctypes.c_void_p(window), ctypes.byref(area)):
                return False
            if not user.GetMonitorInfoW(ctypes.c_void_p(monitor), ctypes.byref(info)):
                return False
            screen_left, screen_top, screen_right, screen_bottom = info[1:5]
            left, top, right, bottom = area[:]
            covers_left_top = left <= screen_left and top <= screen_top
            return covers_left_top and right >= screen_right and bottom >= screen_bottom
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_ForegroundWindow() -> tuple[int, int]:
        """Return the window in front and its process id; (0, 0) for none or our own."""
        try:
            if sys.platform != "win32":
                return 0, 0
            user = ctypes.WinDLL("user32")
            user.GetForegroundWindow.restype = ctypes.c_void_p
            window = user.GetForegroundWindow()
            if not window:
                return 0, 0
            pid = ctypes.c_ulong(0)
            user.GetWindowThreadProcessId(ctypes.c_void_p(window), ctypes.byref(pid))
            if pid.value in (0, os.getpid()):
                return 0, 0
            return int(window), pid.value
        except Exception:
            return 0, 0
        finally:
            pass

    @staticmethod
    def s_IsExclusiveFullScreen() -> bool:
        """Return True while Windows reports a program that owns the whole screen (Direct3D)."""
        try:
            if sys.platform != "win32":
                return False
            state = ctypes.c_int(0)
            asked = ctypes.WinDLL("shell32").SHQueryUserNotificationState(ctypes.byref(state))
            return asked == 0 and state.value == GameWarningConstants.NOTIFY_D3D_FULL_SCREEN
        except Exception as exc:
            raise OSError(f"Full-screen query failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_IsBorderlessGame(window: int, pid: int) -> bool:
        """Return True for a borderless full-screen window that is not a known non-game."""
        try:
            if sys.platform != "win32":
                return False
            name = ctypes.create_unicode_buffer(256)
            ctypes.WinDLL("user32").GetClassNameW(ctypes.c_void_p(window), name, 256)
            if name.value.lower() in GameWarningConstants.IGNORED_WINDOW_CLASSES:
                return False
            if not GameActivityProbe.s_CoversMonitor(window):
                return False
            with ProcessHandle(pid) as program:
                return program.m_get_program_name() not in GameWarningConstants.IGNORED_PROGRAMS
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_FindFullScreenProcess() -> int:
        """Return the process id of a full-screen game in front, or 0."""
        try:
            window, pid = GameActivityProbe.s_ForegroundWindow()
            if not window:
                return 0
            is_game = (
                GameActivityProbe.s_IsExclusiveFullScreen()
                or GameActivityProbe.s_IsBorderlessGame(window, pid)
            )
            return pid if is_game else 0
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

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, GameWarningConstants.STEAM_KEY) as key:
                app_id = int(winreg.QueryValueEx(key, GameWarningConstants.STEAM_VALUE)[0])
            return app_id != 0 and app_id not in GameWarningConstants.STEAM_IGNORED_APPS
        except Exception:
            return False
        finally:
            pass
