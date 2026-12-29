"""Turns "is a game running?" into start, running and ended."""

from collections.abc import Callable

from src.app.enums import GameSessionState
from src.app.game_activity_probe import GameActivityProbe


class RunningGameDetector:
    """Reports STARTED once per game; a failing probe counts as "no game"."""

    def __init__(self, probe: Callable[[], int] | None = None) -> None:
        """probe returns the number of the game session, 0 without a game; tests replace it."""
        try:
            self.__m_probe: Callable[[], int] = probe or GameActivityProbe().m_find_session
            self.__m_session: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize RunningGameDetector") from exc
        finally:
            pass

    def m_poll(self) -> GameSessionState:
        """Ask once and return the state."""
        try:
            session = self.__m_probe()
            started = session not in (0, self.__m_session)
            self.__m_session = session
            if started:
                return GameSessionState.STARTED
            return GameSessionState.RUNNING if session else GameSessionState.NONE
        except Exception:
            return self.__m_failed()
        finally:
            pass

    def __m_failed(self) -> GameSessionState:
        """Forget the game after a failed check."""
        try:
            self.__m_session = 0
            return GameSessionState.NONE
        except Exception:
            return GameSessionState.NONE
        finally:
            pass
