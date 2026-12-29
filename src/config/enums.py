"""Shared enumerations for the user settings and their storage."""

from enum import Enum

from src.common import TextEnum


class HardwareTier(TextEnum):
    """Hardware tier of the machine; it is saved with the settings and controls nothing."""

    BUDGET = "budget"
    MID = "mid"
    HIGH = "high"

    @classmethod
    def s_FromStr(cls, raw: object) -> "HardwareTier":
        """Normalize raw string into a valid HardwareTier, defaulting to HIGH."""
        try:
            parsed = cls.s_TryFromStr(raw)
            if parsed is not None:
                return parsed
            return cls.HIGH
        except Exception:
            return cls.HIGH
        finally:
            pass


class UsageProfile(TextEnum):
    """Answer to "What do you mostly do?"; NOT_ASKED shows the question at the next start."""

    NOT_ASKED = ""
    SKIPPED = "skipped"
    LIGHT_GAMING = "light_gaming"
    STUDIO_STREAMING = "studio_streaming"
    GAME_STREAMING = "game_streaming"
    NOISY_HEADSET = "noisy_headset"
    MEETINGS = "meetings"
    CALLS_AND_CARE = "calls_and_care"


class OverarchingPresetId(TextEnum):
    """Pipeline-wide vocal preset identifiers matching overarchingPresets.ts."""

    CLOSE_BALANCED = "close_balanced"
    CLOSE_NOISY = "close_noisy"
    CLOSE_CONSTRUCTION = "close_construction"
    FAR_QUIET = "far_quiet"
    FAR_NOISY = "far_noisy"
    BROADCAST_PRO = "broadcast_pro"
    CUSTOM = "custom"

    @classmethod
    def s_FromStr(cls, raw: object) -> "OverarchingPresetId":
        """Normalize raw string into OverarchingPresetId, defaulting to CLOSE_BALANCED."""
        try:
            parsed = cls.s_TryFromStr(raw)
            if parsed is not None:
                return parsed
            return cls.CLOSE_BALANCED
        except Exception:
            return cls.CLOSE_BALANCED
        finally:
            pass


class StorageOrigin(Enum):
    """Source from which the active settings document was loaded."""

    DISK_PRIMARY = "disk_primary"
    DISK_BACKUP = "disk_backup"
    FACTORY_DEFAULTS = "factory_defaults"
    MEMORY = "memory"
