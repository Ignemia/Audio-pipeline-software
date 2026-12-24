"""Enums of the application layer."""

from enum import Enum


class GameSessionState(Enum):
    """What the running-game detector sees."""

    NONE = "none"
    STARTED = "started"
    RUNNING = "running"


class GameWarningAction(Enum):
    """Buttons of the game-start warning."""

    DISMISS = "dismiss"
    NEVER_AGAIN = "never_again"
    SMALLER_MODEL = "smaller_model"
