"""Frequency response a node was asked for and really has."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ResponseCurve:
    """Asked-for and real level per frequency, and the (low, high) Hz ranges taken out."""

    m_freqs_hz: tuple[float, ...]
    m_target_db: tuple[float, ...]
    m_response_db: tuple[float, ...]
    m_removed_hz: tuple[tuple[float, float], ...]
