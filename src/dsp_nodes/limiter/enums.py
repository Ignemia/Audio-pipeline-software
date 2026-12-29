"""Peak limiter reaction mode and preset identifier enumerations."""

from src.dsp_core import TextEnum


class LimiterReactionMode(TextEnum):
    """Basic-mode limiter reaction speed profile (fast low-latency vs smooth transparent)."""

    FAST = "fast"
    SMOOTH = "smooth"
