"""Enumeration of the speaker capture's states."""

from enum import Enum


class LoopbackCaptureState(Enum):
    """What the speaker capture for the echo canceller is doing."""

    OFF = "off"
    RUNNING = "running"
    LOST = "lost"  # speaker gone or not startable; the capture thread keeps trying
