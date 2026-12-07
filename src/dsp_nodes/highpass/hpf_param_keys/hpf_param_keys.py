"""High-pass filter canonical parameter key strings."""


class HpfParamKeys:
    """Canonical parameter keys matching webapp JSON state and settings schema."""

    CUTOFF: str = "cutoff"
    SLOPE: str = "slope"
    Q_FACTOR: str = "qFactor"

    ALL_KEYS: tuple[str, ...] = (CUTOFF, SLOPE, Q_FACTOR)
