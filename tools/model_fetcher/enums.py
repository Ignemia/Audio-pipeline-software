"""How a model check or download ended."""

from enum import IntEnum


class ModelFetchOutcome(IntEnum):
    """The values are the exit codes that the setup and run scripts read."""

    READY = 0
    REQUIRED_MISSING = 1  # the speech model or one asked for by name: setup cannot do without it
    OPTIONAL_MISSING = 3  # AI denoise models: the app can download them later
