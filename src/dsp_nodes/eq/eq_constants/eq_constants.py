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

    REMOVE_GAIN_DB: float = -18.0
    SHELF_Q: float = 0.707
    BELL_Q_SCALE: float = 0.7
    SHELF_CORNER: float = 0.5

    # Below FEW_BANDS_LIMIT the bands are octaves apart and need their own shape (EQ-R3).
    FEW_BANDS_LIMIT: int = 7
    FEW_SHELF_Q: float = 0.45
    FEW_BELL_Q_SCALE: float = 0.5
    FEW_SHELF_CORNER: float = 0.4

    REMOVAL_ATTENUATION_DB: float = 48.0
    REMOVAL_MARGIN_DB: float = 0.5
    REMOVAL_RIPPLE_DB: float = 0.1
    REMOVAL_PROBE_POINTS: int = 256

    GRID_POINTS: int = 200
    GRID_NYQUIST_RATIO: float = 0.45
    EDGE_NYQUIST_RATIO: float = 0.495
    RESPONSE_FLOOR_DB: float = -120.0
