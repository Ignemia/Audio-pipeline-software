"""Result of one design: coefficients and the reported curves."""

from dataclasses import dataclass

import numpy as np

from src.dsp_nodes.eq.eq_settings import EqSettings


@dataclass(frozen=True)
class EqDesign:
    """Result of one design: coefficients and the reported curves."""

    m_settings: EqSettings  # what was designed, together with the rate
    m_sample_rate: int
    m_sos: np.ndarray
    m_output_gain_db: float
    m_freqs_hz: np.ndarray
    m_target_db: np.ndarray
    m_response_db: np.ndarray
    m_removed_hz: np.ndarray
