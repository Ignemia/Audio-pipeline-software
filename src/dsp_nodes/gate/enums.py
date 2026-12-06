"""Noise Gate enumerations for 5-state FSM phases and sidechain detector modes."""

from enum import Enum


class GateState(Enum):
    """Five-state Noise Gate envelope state machine phases."""

    CLOSED = "CLOSED"
    ATTACK = "ATTACK"
    OPEN = "OPEN"
    HOLD = "HOLD"
    RELEASE = "RELEASE"


class GateDetectMode(Enum):
    """Sidechain level detection topology for NoiseGateNode."""

    RMS = "RMS"
    PEAK = "Peak"

    @classmethod
    def try_from_str(cls, raw: object) -> "GateDetectMode | None":
        """Parse case-insensitive detector mode string into canonical enum member."""
        try:
            if not isinstance(raw, str):
                return None
            normalized = raw.strip().lower()
            if normalized == "rms":
                return cls.RMS
            if normalized == "peak":
                return cls.PEAK
            return None
        except Exception:
            return None
        finally:
            pass

