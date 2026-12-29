"""Shared enumerations for the user settings and their storage."""

from enum import Enum

from src.dsp_core import TextEnum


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
    FAR_QUIET = "far_quiet"
    FAR_NOISY = "far_noisy"

    def m_is_setup(self) -> bool:
        """Return True for a ready-made setup, False for the two answers that name none."""
        try:
            return self not in (UsageProfile.NOT_ASKED, UsageProfile.SKIPPED)
        except Exception:
            return False
        finally:
            pass


class OverarchingPresetId(TextEnum):
    """Pipeline-wide vocal preset identifiers matching overarchingPresets.ts."""

    CLOSE_BALANCED = "close_balanced"
    CLOSE_NOISY = "close_noisy"
    CLOSE_CONSTRUCTION = "close_construction"
    FAR_QUIET = "far_quiet"
    FAR_NOISY = "far_noisy"
    BROADCAST_PRO = "broadcast_pro"
    CUSTOM = "custom"


class SettingsSaving(Enum):
    """When a change of the settings is written, and what happens when that fails."""

    NOW = "now"  # an unsaved change is taken back
    NOW_OR_NEXT = "now_or_next"  # an unsaved change stays and is written with the next one
    SOON = "soon"  # written when no further change came for a moment


class StorageOrigin(Enum):
    """Source from which the active settings document was loaded."""

    DISK_PRIMARY = "disk_primary"
    DISK_BACKUP = "disk_backup"
    FACTORY_DEFAULTS = "factory_defaults"
    MEMORY = "memory"
