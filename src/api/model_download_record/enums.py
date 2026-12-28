"""State of the explicit download of a model."""

from enum import Enum


class ModelDownloadState(Enum):
    """Lifecycle of one background model download."""

    IDLE = "idle"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
