"""Decides whether a starting game deserves the warning."""

from src.app.enums import GameSessionState
from src.dsp_nodes.denoise import DenoiseEngineId


class GameWarningPolicy:
    """Only at a game start, only for demanding models, only when the user allows it."""

    DEMANDING: frozenset[DenoiseEngineId] = frozenset(
        {DenoiseEngineId.INWORLD, DenoiseEngineId.DPDFNET_8}
    )

    def m_should_warn(
        self, state: GameSessionState, engine: DenoiseEngineId | None, enabled: bool
    ) -> bool:
        """Return True when the warning should open."""
        try:
            return enabled and state == GameSessionState.STARTED and engine in self.DEMANDING
        except Exception:
            return False
        finally:
            pass
