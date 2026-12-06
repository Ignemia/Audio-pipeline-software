"""Configuration constants for the unique DSP scalar constants guard test."""


class ConstantsGuardConfig:
    """Names reserved to DspConstants and the folders scanned for redefinitions."""

    RESERVED: tuple[str, ...] = (
        "UNITY",
        "HALF",
        "MS_PER_SEC",
        "TWO_PI",
        "DB_BASE",
        "DB_AMP_FACTOR",
        "DB_POWER_FACTOR",
        "DB_POWER_MULT",
        "DB_DIVISOR",
        "DB_MULTIPLIER",
    )
    ZERO_ALIASES: tuple[str, ...] = ("ZERO",)
    SCAN_DIRS: tuple[str, ...] = ("src/dsp", "src/dsp_nodes", "src/dsp_math")
    OWNER_FILE: str = "dsp_constants/dsp_constants.py"
    UNITY_VALUE: float = 1.0
    DB_AMP: float = 20.0
    DB_POW: float = 10.0
