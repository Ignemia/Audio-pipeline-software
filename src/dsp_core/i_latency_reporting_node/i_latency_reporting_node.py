"""Capability: nodes that hold the voice back."""

from abc import ABC, abstractmethod


class ILatencyReportingNode(ABC):
    """Nodes without this capability add no delay.

    A node that failed, also one that the fault breaker switched off, keeps its delay: its
    transition or its own fault output plays the delayed input, so the voice does not jump.
    """

    @abstractmethod
    def m_get_latency_samples(self) -> int:
        """Return the delay in samples of the audio device."""
        ...
