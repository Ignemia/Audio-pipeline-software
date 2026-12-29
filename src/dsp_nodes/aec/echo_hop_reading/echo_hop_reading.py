"""Meter values of the echo canceller after its last hop."""

from dataclasses import dataclass


@dataclass(frozen=True)
class EchoHopReading:
    """What the engines of one EchoHopProcessor report."""

    m_delay_ms: float
    m_is_delay_locked: bool
    m_is_double_talk: bool
    m_erle_db: float
    m_divergence_resets: int
    m_dereverb_reduction_db: float
    m_howl_bins: int
