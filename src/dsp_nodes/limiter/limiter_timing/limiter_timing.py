"""Immutable timing triple of a limiter reaction mode."""

from dataclasses import dataclass


@dataclass(frozen=True)
class LimiterTiming:
    """Release, lookahead and hold time that a reaction mode sets together."""

    m_release_ms: float
    m_lookahead_ms: float
    m_hold_ms: float
