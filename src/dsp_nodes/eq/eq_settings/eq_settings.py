"""Input of one design."""

from dataclasses import dataclass

from src.dsp_math import CurveType


@dataclass(frozen=True)
class EqSettings:
    """Input of one design."""

    m_frequencies: tuple[float, ...]
    m_gains_db: tuple[float, ...]
    m_curve_type: CurveType
    m_slopes: tuple[float, ...]
    m_slope_manual: tuple[bool, ...]
    m_output_gain_db: float
