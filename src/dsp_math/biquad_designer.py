"""Butterworth filter design to second-order sections."""

from enum import Enum

import numpy as np
from scipy import signal


class FilterKind(Enum):
    """Supported Butterworth response types."""

    HIGHPASS = "highpass"
    LOWPASS = "lowpass"


class BiquadDesigner:
    """Designs Butterworth SOS cascades."""

    @classmethod
    def butter_sos(cls, kind: FilterKind, order: int, normalized_cutoff: float) -> np.ndarray:
        """Return SOS coefficients for a cutoff normalized to Nyquist (0..1)."""
        return np.asarray(
            signal.butter(order, normalized_cutoff, btype=kind.value, output="sos"),
            dtype=np.float64,
        )
