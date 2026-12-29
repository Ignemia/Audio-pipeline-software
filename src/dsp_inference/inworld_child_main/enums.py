"""Enumeration of the exit codes of the Inworld process."""

from enum import IntEnum


class InworldChildExit(IntEnum):
    """Exit code of the Inworld process."""

    OK = 0
    USAGE = 1
    NOT_READY = 2
    FAILED = 3
