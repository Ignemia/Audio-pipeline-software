"""Peak limiter reaction mode and preset identifier enumerations."""

from src.dsp_core import TextEnum


class LimiterReactionMode(TextEnum):
    """Basic-mode limiter reaction speed profile (fast low-latency vs smooth transparent)."""

    FAST = "fast"
    SMOOTH = "smooth"


class LimiterPresetId(TextEnum):
    """Five calibrated True-Peak limiter preset identifiers."""

    GAMER_SCREAM = "gamer_scream"
    OPUS_DISCORD_SAFE = "opus_discord_safe"
    HEADPHONE_SAFE = "headphone_safe"
    BROADCAST_MASTER = "broadcast_master"
    LOUD_MAX = "loud_max"
