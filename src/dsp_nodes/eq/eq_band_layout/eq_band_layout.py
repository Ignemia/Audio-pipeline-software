# ruff: noqa: ARG002, ARG004  (M14 contract skeleton; removed with the implementation)
"""Qualities, section kinds, band edges and removed regions."""

import numpy as np

from src.dsp_math import EqSectionKind
from src.dsp_nodes.eq.eq_settings import EqSettings


class EqBandLayout:
    """Qualities, section kinds, band edges and removed regions."""

    @staticmethod
    def s_Qualities(frequencies: np.ndarray) -> np.ndarray:
        """Return one Q per band."""
        try:
            return np.full(np.shape(frequencies), np.nan)
        except Exception:
            return np.full(np.shape(frequencies), np.nan)
        finally:
            pass

    @staticmethod
    def s_SectionKinds(count: int) -> tuple[EqSectionKind, ...]:
        """Shelf or bell per band."""
        try:
            return ()
        except Exception:
            return ()
        finally:
            pass

    @staticmethod
    def s_BandEdges(frequencies: np.ndarray) -> np.ndarray:
        """Return the edges between bands."""
        try:
            return np.empty(0, dtype=np.float64)
        except Exception:
            return np.empty(0, dtype=np.float64)
        finally:
            pass

    @staticmethod
    def s_RemovedRanges(settings: EqSettings) -> np.ndarray:
        """Return merged (low, high) Hz rows."""
        try:
            return np.empty((0, 2), dtype=np.float64)
        except Exception:
            return np.empty((0, 2), dtype=np.float64)
        finally:
            pass
