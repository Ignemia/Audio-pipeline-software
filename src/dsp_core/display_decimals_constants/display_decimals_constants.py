"""Decimals of displayed values."""

class DisplayDecimalsConstants:
    """Rounding of the values that cards and events show."""

    PROBABILITY_DECIMALS: int = 4  # speech probability
    TELEMETRY_DECIMALS: int = 2  # node card values: levels in dB, ratios
    TELEMETRY_OFFSET_DECIMALS: int = 6  # DC offset estimate, in full-scale units
