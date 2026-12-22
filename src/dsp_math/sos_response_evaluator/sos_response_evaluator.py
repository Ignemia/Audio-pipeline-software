# ruff: noqa: ARG002, ARG004  (M14 contract skeleton; removed with the implementation)
"""Magnitude response of an SOS cascade."""

import numpy as np


class SosResponseEvaluator:
    """Magnitude response of an SOS cascade."""

    @staticmethod
    def s_MagnitudeDb(sos: np.ndarray, freqs_hz: np.ndarray, sample_rate: int) -> np.ndarray:
        """Return the cascade magnitude in dB at freqs_hz."""
        try:
            return np.full(np.shape(freqs_hz), np.nan)
        except Exception:
            return np.full(np.shape(freqs_hz), np.nan)
        finally:
            pass
