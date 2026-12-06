"""Enumerations for output level control stages."""

from enum import Enum


class GeometryFadePhase(Enum):
    """Duck / rebuild / refill / restore phases of a live geometry change (KD-005)."""

    IDLE = "idle"
    FADE_OUT = "fade_out"
    REFILL = "refill"
    FADE_IN = "fade_in"

    def m_is_active(self) -> bool:
        """Return True while a transition owns the output and state must not rebuild."""
        try:
            return self is not GeometryFadePhase.IDLE
        except Exception:
            return False
        finally:
            pass
