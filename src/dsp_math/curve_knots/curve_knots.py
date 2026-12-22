"""Curve points: x = log2 Hz, y = dB, slopes and manual flags."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class CurveKnots:
    """Curve points: x = log2 Hz, y = dB, slopes and manual flags."""

    m_x: np.ndarray
    m_y: np.ndarray
    m_slopes: np.ndarray
    m_manual: np.ndarray
