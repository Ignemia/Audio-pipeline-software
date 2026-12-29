"""Peak limiter canonical parameter key strings."""


class LimiterParamKeys:
    """Canonical parameter keys of REST payloads and saved settings."""

    CEILING: str = "ceiling"
    RELEASE: str = "release"
    LOOKAHEAD: str = "lookahead"
    HOLD_MS: str = "holdMs"
    REACTION_MODE: str = "reactionMode"
    TRUE_PEAK: str = "truePeak"
    AUTO_RELEASE: str = "autoRelease"

    TIMING_KEYS: tuple[str, ...] = (RELEASE, LOOKAHEAD, HOLD_MS)
    MACRO_KEYS: tuple[str, ...] = (REACTION_MODE,)  # it chooses the times

