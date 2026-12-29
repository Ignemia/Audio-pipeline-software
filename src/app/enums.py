"""Enums of the application layer."""

from enum import Enum, IntEnum


class AppExitCode(IntEnum):
    """Exit status of the application process."""

    OK = 0
    FAILED = 1
    USAGE = 2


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
