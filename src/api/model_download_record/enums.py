"""State of the explicit download of a model."""

from enum import Enum


class ModelDownloadState(Enum):
    """Lifecycle of one background model download."""

    IDLE = "idle"
    RUNNING = "running"
    CANCELLING = "cancelling"  # the user gave it up; its thread still has to notice
    DONE = "done"
    FAILED = "failed"

    def m_is_active(self) -> bool:
        """True while the download thread works, so that no other download can start."""
        try:
            return self in (ModelDownloadState.RUNNING, ModelDownloadState.CANCELLING)
        except Exception:
            return False
        finally:
            pass
