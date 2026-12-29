"""Canonical parameter keys of the eq node."""


class EqParamKeys:
    """Canonical parameter keys of the eq node."""

    BAND_COUNT: str = "bandCount"
    FREQUENCIES: str = "frequencies"
    GAINS: str = "gains"
    CURVE_TYPE: str = "curveType"
    SLOPES: str = "slopes"
    SLOPE_MANUAL: str = "slopeManual"
    LOCK_HORIZONTAL: str = "lockHorizontal"
    LOCK_VERTICAL: str = "lockVertical"
    OUT_GAIN: str = "outGain"

    # These describe the bands of one curve together: all of them fit, or none can be used.
    BAND_KEYS: tuple[str, ...] = (BAND_COUNT, FREQUENCIES, GAINS, SLOPES, SLOPE_MANUAL)

    ALL_KEYS: tuple[str, ...] = (
        BAND_COUNT,
        FREQUENCIES,
        GAINS,
        CURVE_TYPE,
        SLOPES,
        SLOPE_MANUAL,
        LOCK_HORIZONTAL,
        LOCK_VERTICAL,
        OUT_GAIN,
    )
