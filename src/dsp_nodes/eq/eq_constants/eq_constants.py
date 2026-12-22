"""Ranges and fixed numbers of the eq node."""


class EqConstants:
    """Ranges and fixed numbers of the eq node."""

    DEFAULT_NAME: str = "Graphic EQ"
    MIN_BANDS: int = 3
    MAX_BANDS: int = 32
    DEFAULT_BANDS: int = 10
    MIN_GAIN_DB: float = -18.0
    MAX_GAIN_DB: float = 18.0
    MIN_FREQUENCY_HZ: float = 20.0
    MAX_FREQUENCY_HZ: float = 20000.0
    MIN_SPACING_HZ: float = 5.0
