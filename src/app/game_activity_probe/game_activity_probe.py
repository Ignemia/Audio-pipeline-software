"""Windows check for a running game: full-screen programs and Steam's own record."""

import ctypes
import sys

from src.app.game_warning_constants import GameWarningConstants
from src.win32 import ForegroundWindow, ProcessHandle


class GameActivityProbe:
    """Finds a game once, then follows its process, so Alt+Tab does not end the session."""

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
            self.__m_game_pid = self.c_FindFullScreenProcess()
            return self.__m_game_pid != 0 or self.c_IsSteamGameRunning()
        except Exception as exc:
            raise OSError(f"Game search failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_IsExclusiveFullScreen() -> bool:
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
    def c_IsBorderlessGame(window: ForegroundWindow) -> bool:
        """Return True for a borderless full-screen window that is not a known non-game."""
        try:
            class_name = window.m_get_class_name().lower()
            if class_name in GameWarningConstants.IGNORED_WINDOW_CLASSES:
                return False
            if not window.m_is_covering_screen():
                return False
            with ProcessHandle(window.m_get_process_id()) as program:
                return program.m_get_program_name() not in GameWarningConstants.IGNORED_PROGRAMS
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_FindFullScreenProcess() -> int:
        """Return the process id of a full-screen game in front, or 0."""
        try:
            front = ForegroundWindow.s_Find()
            if front is None:
                return 0
            is_game = (
                GameActivityProbe.c_IsExclusiveFullScreen()
                or GameActivityProbe.c_IsBorderlessGame(front)
            )
            return front.m_get_process_id() if is_game else 0
        except Exception:
            return 0
        finally:
            pass

    @staticmethod
    def c_IsSteamGameRunning() -> bool:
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
