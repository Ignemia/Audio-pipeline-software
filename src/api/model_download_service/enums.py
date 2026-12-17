"""State of the explicit Silero model download."""

from enum import Enum


class ModelDownloadState(Enum):
    """Lifecycle of one background model download."""

    IDLE = "idle"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
