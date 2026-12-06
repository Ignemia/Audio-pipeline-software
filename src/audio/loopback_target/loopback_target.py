"""Resolved loopback endpoint and run flag."""

from dataclasses import dataclass


@dataclass(frozen=True)
class LoopbackTarget:
    """Resolved loopback endpoint ID and run flag."""

    m_device: str
    m_should_run: bool
