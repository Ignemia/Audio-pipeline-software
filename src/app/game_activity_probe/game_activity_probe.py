"""Windows check for a running game: full-screen programs and Steam's own record."""

import ctypes
import sys

from src.app.game_warning_constants import GameWarningConstants
from src.win32 import ForegroundWindow, ProcessHandle


class GameActivityProbe:
    """Finds games and follows their processes, so Alt+Tab does not end a session."""

    def __init__(self) -> None:
        """Start without a known game."""
        try:
            self.__m_games: dict[int, int] = {}  # process id of a followed game -> its start time
            self.__m_session: int = 0
            self.__m_is_playing: bool = False
        except Exception as exc:
            raise RuntimeError("Failed to initialize GameActivityProbe") from exc
        finally:
            pass

    def m_find_session(self) -> int:
        """Return the number of the present game session; 0 while no game runs.

        Another full-screen program in front starts a new session, so a program wrongly taken for
        a game does not hide the real one. Going back to a known one does not.
        """
        try:
            if sys.platform != "win32":
                return 0
            self.__m_forget_ended_games()
            is_new = self.__m_follow(self.c_FindFullScreenProcess())
            is_playing = bool(self.__m_games) or self.c_IsSteamGameRunning()
            if is_playing and (is_new or not self.__m_is_playing):
                self.__m_session += 1
            self.__m_is_playing = is_playing
            return self.__m_session if is_playing else 0
        except Exception:
            return 0
        finally:
            pass

    def __m_forget_ended_games(self) -> bool:
        """Drop the games that ended; the start time tells a reused process id apart."""
        try:
            for process_id, started in tuple(self.__m_games.items()):
                with ProcessHandle(process_id) as game:
                    if not game.m_is_running() or game.m_get_start_time() != started:
                        del self.__m_games[process_id]
            return True
        except Exception as exc:
            raise OSError(f"Game process check failed: {exc}") from exc
        finally:
            pass

    def __m_follow(self, process_id: int) -> bool:
        """Remember a full-screen game (0 = none); True when it is another game than before."""
        try:
            if process_id == 0 or process_id in self.__m_games:
                return False
            is_seen_by_steam = self.__m_is_playing and not self.__m_games  # the same game
            with ProcessHandle(process_id) as game:
                self.__m_games[process_id] = game.m_get_start_time()
            return not is_seen_by_steam
        except Exception as exc:
            raise OSError(f"Game process check failed: {exc}") from exc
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
