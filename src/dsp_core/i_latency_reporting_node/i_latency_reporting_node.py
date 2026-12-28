"""Capability: nodes that hold the voice back."""

from abc import ABC, abstractmethod


class ILatencyReportingNode(ABC):
    """Nodes without this capability add no delay."""

    @abstractmethod
    def m_get_latency_samples(self) -> int:
        """Return the delay in samples of the audio device."""
        ...

    def m_keeps_delay_when_tripped(self) -> bool:
        """Return True if the sound stays delayed after the fault breaker switched it off."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass
