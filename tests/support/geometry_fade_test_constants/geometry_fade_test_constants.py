"""Fixture rates, ramp lengths, and tolerances for GeometryFadeSequencer tests."""


class GeometryFadeTestConstants:
    """Fixture rates, ramp lengths, and tolerances for the sequencer tests."""

    RATE: int = 48000
    LOW_RATE: int = 8000
    RAMP_SAMPLES: int = 48
    LOW_RATE_RAMP_SAMPLES: int = 8
    HALF_RAMP_SAMPLES: int = 24
    TOL: float = 1e-6
