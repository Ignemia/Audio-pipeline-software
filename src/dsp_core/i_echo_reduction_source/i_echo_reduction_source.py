"""Capability: nodes that can say how much echo they remove."""

from abc import ABC, abstractmethod


class IEchoReductionSource(ABC):
    """A node that measures its echo reduction."""

    @abstractmethod
    def m_get_echo_reduction_db(self) -> float | None:
        """Return the measured echo return loss enhancement in dB, or None without a figure."""
        ...
