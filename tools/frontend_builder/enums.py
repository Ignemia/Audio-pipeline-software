"""How a build ended."""

from enum import IntEnum


class BuildOutcome(IntEnum):
    """The values are the exit codes that the setup and run scripts read."""

    READY = 0
    NO_BUILD = 1
    OLD_BUILD_KEPT = 3
