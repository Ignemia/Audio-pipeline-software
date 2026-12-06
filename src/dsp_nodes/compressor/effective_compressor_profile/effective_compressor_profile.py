"""Immutable effective parameter profile resolved for CompressorNode."""

from dataclasses import dataclass


@dataclass(frozen=True)
class EffectiveCompressorProfile:
    """Resolved downward + upward compression parameters for the active operating mode."""

    m_thresh_db: float
    m_ratio: float
    m_knee_db: float
    m_attack_ms: float
    m_release_ms: float
    m_makeup_db: float
    m_upward_max_db: float
    m_upward_ratio: float
    m_upward_thresh_db: float
    m_upward_floor_db: float
    m_upward_cutoff_db: float

