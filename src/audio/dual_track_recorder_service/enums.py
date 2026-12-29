"""Enumeration of the recorder's states."""

from enum import Enum


class RecorderStatus(Enum):
    """Lifecycle states of DualTrackRecorderService."""

    IDLE = "IDLE"
    RECORDING = "RECORDING"
    FINALIZING = "FINALIZING"
    ERROR = "ERROR"
