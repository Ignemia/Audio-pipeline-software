"""Decides whether a starting game deserves the warning."""

from src.app.enums import GameSessionState
from src.dsp_nodes.denoise import DenoiseEngineId, DenoiseParameterConfig


class GameWarningPolicy:
    """Only at a game start, only for demanding models, only when the user allows it.

    The caller passes no engine while noise removal runs on another device than the game.
    """

    def m_should_warn(
        self, state: GameSessionState, engine: DenoiseEngineId | None, enabled: bool
    ) -> bool:
        """Return True when the warning should open."""
        try:
            demanding = engine in DenoiseParameterConfig.DEMANDING_ENGINES
            return enabled and state == GameSessionState.STARTED and demanding
        except Exception:
            return False
        finally:
            pass
