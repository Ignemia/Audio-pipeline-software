"""Butterworth filter design to second-order sections."""

import numpy as np
from scipy import signal

from src.dsp_math.enums import FilterKind


class BiquadDesigner:
    """Designs Butterworth SOS cascades."""

    @staticmethod
    def s_ButterSos(kind: FilterKind, order: int, normalized_cutoff: float) -> np.ndarray:
        """Return SOS coefficients for a cutoff normalized to Nyquist (0..1)."""
        try:
            if kind is None or order <= 0:
                return np.empty((0, 6), dtype=np.float64)
            return np.asarray(
                signal.butter(order, normalized_cutoff, btype=kind.value, output="sos"),
                dtype=np.float64,
            )
        except Exception as exc:
            raise RuntimeError("BiquadDesigner.s_ButterSos failed") from exc
        finally:
            pass
