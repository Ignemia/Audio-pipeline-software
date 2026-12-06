"""Peak limiter reaction mode and preset identifier enumerations."""

from enum import Enum


class LimiterReactionMode(Enum):
    """Basic-mode limiter reaction speed profile (fast low-latency vs smooth transparent)."""

    FAST = "fast"
    SMOOTH = "smooth"

    @classmethod
    def try_from_str(cls, raw: object) -> "LimiterReactionMode | None":
        """Parse case-insensitive reaction mode string into canonical enum member."""
        try:
            if not isinstance(raw, str):
                return None
            normalized = raw.strip().lower()
            if normalized == cls.FAST.value:
                return cls.FAST
            if normalized == cls.SMOOTH.value:
                return cls.SMOOTH
            return None
        except Exception:
            return None
        finally:
            pass


class LimiterPresetId(Enum):
    """Five calibrated True-Peak limiter preset identifiers."""

    GAMER_SCREAM = "gamer_scream"
    OPUS_DISCORD_SAFE = "opus_discord_safe"
    HEADPHONE_SAFE = "headphone_safe"
    BROADCAST_MASTER = "broadcast_master"
    LOUD_MAX = "loud_max"

    @classmethod
    def try_from_str(cls, raw: object) -> "LimiterPresetId | None":
        """Parse case-insensitive preset identifier string."""
        try:
            if not isinstance(raw, str):
                return None
            normalized = raw.strip().lower()
            for member in cls:
                if member.value == normalized:
                    return member
            return None
        except Exception:
            return None
        finally:
            pass

