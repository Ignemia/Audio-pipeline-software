# ruff: noqa: ARG002, ARG004  (M14 contract skeleton; removed with the implementation)
"""Least-squares filter gains for a target curve."""

import numpy as np

from src.dsp_math.enums import EqSectionKind


class EqGainFitter:
    """Least-squares filter gains for a target curve."""

    @staticmethod
    def s_Fit(
        kinds: tuple[EqSectionKind, ...],
        centers_hz: np.ndarray,
        qualities: np.ndarray,
        grid_hz: np.ndarray,
        target_db: np.ndarray,
        weights: np.ndarray,
        sample_rate: int,
    ) -> np.ndarray:
        """Return one filter gain in dB per band."""
        try:
            return np.full(np.shape(centers_hz), np.nan)
        except Exception:
            return np.full(np.shape(centers_hz), np.nan)
        finally:
            pass
