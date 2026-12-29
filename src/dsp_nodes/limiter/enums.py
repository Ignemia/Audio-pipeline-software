"""Peak limiter reaction mode enumeration."""

from src.dsp_core import TextEnum


class LimiterReactionMode(TextEnum):
    """Basic-mode limiter reaction speed profile (fast low-latency vs smooth transparent)."""

    FAST = "fast"
    SMOOTH = "smooth"
