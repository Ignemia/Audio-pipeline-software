"""How a stop request ended."""

from enum import IntEnum


class StopRequestOutcome(IntEnum):
    """The values are the exit codes that run.ps1 reads."""

    SENT = 0
    NOT_SENT = 1
    USAGE = 2
