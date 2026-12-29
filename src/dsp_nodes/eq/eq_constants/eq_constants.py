"""Ranges and fixed numbers of the eq node."""

from src.dsp_core import DspBaseConstants


class EqConstants:
    """Ranges and fixed numbers of the eq node."""

    DEFAULT_NAME: str = "Graphic EQ"
    MIN_BANDS: int = 3
    MAX_BANDS: int = 32
    DEFAULT_BANDS: int = 10
    DEFAULT_FREQUENCIES: tuple[float, ...] = (
        31.25,
        62.5,
        125.0,
        250.0,
        500.0,
        1000.0,
        2000.0,
        4000.0,
        8000.0,
        16000.0,
    )
    # The bands of the built-in presets.
    PRESET_FREQUENCIES: tuple[float, ...] = (
        25.0, 40.0, 63.0, 100.0, 160.0, 250.0, 400.0, 630.0,
        1000.0, 1600.0, 2500.0, 4000.0, 6300.0, 10000.0, 16000.0,
    )  # fmt: skip
    MIN_GAIN_DB: float = -18.0
    MAX_GAIN_DB: float = 18.0
    MIN_FREQUENCY_HZ: float = 20.0
    MAX_FREQUENCY_HZ: float = 20000.0
    MIN_SPACING_HZ: float = 4.9
    MAX_SLOPE_DB_PER_OCT: float = 96.0

    REMOVE_GAIN_DB: float = -18.0
    SHELF_Q: float = 0.707
    BELL_Q_SCALE: float = 0.6
    SHELF_CORNER: float = 0.5

    # Below FEW_BANDS_LIMIT the bands are octaves apart: own shape (DSP_SPECIFICATION.md EQ-R3).
    FEW_BANDS_LIMIT: int = 7
    FEW_SHELF_Q: float = 0.45
    FEW_BELL_Q_SCALE: float = 0.5
    FEW_SHELF_CORNER: float = 0.4

    REMOVAL_ATTENUATION_DB: float = 48.0
    REMOVAL_MARGIN_DB: float = 0.5
    REMOVAL_RIPPLE_DB: float = 0.1
    REMOVAL_PROBE_POINTS: int = 256

    GRID_POINTS: int = 200
    POINT_WEIGHT: float = 6.0
    EDGE_NYQUIST_RATIO: float = 0.495
    # A kept band above the sample rate's top still marks audible sound when the removed region
    # ends at least this ratio below the top.
    CLIPPED_EDGE_RATIO: float = 1.12
    FLAT_LIMIT_DB: float = 1e-6
    RESPONSE_FLOOR_DB: float = -120.0

    # New filters run unheard this long before the fade (DSP_SPECIFICATION.md EQ-R12).
    WARMUP_MS: float = 20.0
    CROSSFADE_MS: float = 20.0
    SCRATCH_CAPACITY: int = DspBaseConstants.MAX_BLOCK_SAMPLES
    WORKER_JOIN_SECONDS: float = 2.0
    WORKER_NAME: str = "eq-design"
    MSG_BAD_VALUE: str = "The equalizer cannot use this value for '{key}'; it needs {expected}"
    EXPECTED_BAND_COUNT: str = f"a whole number from {MIN_BANDS} to {MAX_BANDS}"
    EXPECTED_CURVE_TYPE: str = "one of {names}"
    EXPECTED_SWITCH: str = "on or off (true or false)"
    EXPECTED_NUMBER: str = "a number from {low} to {high}"
    EXPECTED_LIST: str = f"a list of {MIN_BANDS} to {MAX_BANDS} entries"
    EXPECTED_NUMBERS: str = "every entry a number from {low} to {high}"
    EXPECTED_FLAGS: str = "every entry 0 or 1"
    MSG_LENGTHS: str = "The equalizer needs one frequency, gain and slope for every band"
    MSG_SPACING: str = (
        f"The bands of the equalizer must be at least {MIN_SPACING_HZ:g} Hz apart, from low to high"
    )
