"""Configuration constants for the unique DSP scalar constants guard test."""


class ConstantsGuardConfig:
    """Names reserved to one owner file and the folders scanned for redefinitions."""

    OWNER_FILE: str = "dsp_math/dsp_constants/dsp_constants.py"
    TIME_OWNER_FILE: str = "dsp_core/time_unit_constants/time_unit_constants.py"
    RESERVED_OWNERS: dict[str, str] = {
        "ZERO": OWNER_FILE,
        "ZERO_FLOAT": OWNER_FILE,
        "UNITY": OWNER_FILE,
        "HALF": OWNER_FILE,
        "TWO_PI": OWNER_FILE,
        "DB_BASE": OWNER_FILE,
        "DB_AMP_FACTOR": OWNER_FILE,
        "DB_POWER_FACTOR": OWNER_FILE,
        "MS_PER_SEC": TIME_OWNER_FILE,
    }
    SCAN_PATTERN: str = "dsp_*"
    UNITY_VALUE: float = 1.0
    DB_AMP: float = 20.0
    DB_POW: float = 10.0
