"""Enumerations of the SSE client channel."""

from enum import Enum, auto


class SsePopOutcome(Enum):
    """What waiting for the next frame of a channel ended with."""

    FRAME = auto()
    TIMEOUT = auto()
    CLOSED = auto()
