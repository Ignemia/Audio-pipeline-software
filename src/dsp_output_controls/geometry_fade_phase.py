"""Transition phases a level stage walks through when its window geometry changes live."""

from enum import Enum


class GeometryFadePhase(Enum):
    """Duck / rebuild / refill / restore phases of a live geometry change (``KD-005``)."""

    IDLE = "idle"
    FADE_OUT = "fade_out"
    REFILL = "refill"
    FADE_IN = "fade_in"

    def is_active(self) -> bool:
        """Return True while a transition owns the output and the state must not be rebuilt."""
        return self is not GeometryFadePhase.IDLE
