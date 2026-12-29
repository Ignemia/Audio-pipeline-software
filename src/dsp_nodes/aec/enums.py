"""Echo Cancellation enumerations for delay alignment mode and operating state."""

from enum import Enum

from src.dsp_core import TextEnum


class AecDelayMode(TextEnum):
    """Acoustic delay alignment mode."""

    AUTO = "auto"
    MANUAL = "manual"


class AecPresetId(TextEnum):
    """Built-in Echo Cancellation preset identifiers."""

    DESK_SPEAKERS = "desk_speakers"
    LIVING_ROOM = "living_room"
    HEADPHONE_LEAK = "headphone_leak"
    DEREVERB_ONLY = "dereverb_only"


class AecOperatingState(Enum):
    """Canonical AEC operating state distinguishing idle loopback from active cancellation."""

    IDLE_NO_REF = "IDLE_NO_REF"
    CONVERGING = "CONVERGING"
    LOCKED = "LOCKED"
    DOUBLE_TALK = "DOUBLE_TALK"

    @classmethod
    def c_FromRuntimeFlags(
        cls,
        has_ref: bool,
        locked: bool,
        dtd: bool,
    ) -> "AecOperatingState":
        """Derive honest operating state from active reference, lock status, and double-talk."""
        try:
            if not has_ref:
                return cls.IDLE_NO_REF
            if dtd:
                return cls.DOUBLE_TALK
            if locked:
                return cls.LOCKED
            return cls.CONVERGING
        except Exception:
            return cls.IDLE_NO_REF
        finally:
            pass

