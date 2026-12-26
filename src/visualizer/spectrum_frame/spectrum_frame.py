"""One picture of the live spectrum."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class SpectrumFrame:
    """Band levels before and after the equalizer; active is False without equalizer audio."""

    m_active: bool
    m_freqs_hz: np.ndarray
    m_before_db: np.ndarray
    m_after_db: np.ndarray
