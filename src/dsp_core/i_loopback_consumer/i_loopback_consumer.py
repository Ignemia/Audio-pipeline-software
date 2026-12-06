"""Capability: nodes that need the system-audio loopback capture open."""

from abc import ABC, abstractmethod


class ILoopbackConsumer(ABC):
    """A node consuming the speaker loopback reference stream (e.g. echo cancellation)."""

    @abstractmethod
    def m_is_loopback_required(self) -> bool:
        """Return True when loopback capture should currently be running for this node."""
        ...

    @abstractmethod
    def m_get_reference_device(self) -> str:
        """Return the loopback endpoint identifier this node wants to capture."""
        ...
