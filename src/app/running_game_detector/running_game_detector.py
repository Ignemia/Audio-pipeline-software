"""Turns "is a game running?" into start, running and ended."""

from collections.abc import Callable

from src.app.enums import GameSessionState
from src.app.game_activity_probe import GameActivityProbe


class RunningGameDetector:
    """Reports STARTED once per game; a failing probe counts as "no game"."""

    def __init__(self, probe: Callable[[], bool] | None = None) -> None:
        """probe replaces the Windows checks in tests."""
        try:
            self.__m_probe: Callable[[], bool] = probe or GameActivityProbe().m_is_game_running
            self.__m_playing: bool = False
        except Exception as exc:
            raise RuntimeError("Failed to initialize RunningGameDetector") from exc
        finally:
            pass

    def m_poll(self) -> GameSessionState:
        """Ask once and return the state."""
        try:
            playing = self.__m_probe()
            started = playing and not self.__m_playing
            self.__m_playing = playing
            if started:
                return GameSessionState.STARTED
            return GameSessionState.RUNNING if playing else GameSessionState.NONE
        except Exception:
            return self.__m_failed()
        finally:
            pass

    def __m_failed(self) -> GameSessionState:
        """Forget the game after a failed check."""
        try:
            self.__m_playing = False
            return GameSessionState.NONE
        except Exception:
            return GameSessionState.NONE
        finally:
            pass
