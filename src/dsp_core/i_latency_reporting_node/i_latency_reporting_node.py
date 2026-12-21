"""Capability: nodes whose output lags their input by a known number of samples."""

from abc import ABC, abstractmethod


class ILatencyReportingNode(ABC):
    """Nodes without this capability add no delay; the graph aligns branches that meet by it."""

    @abstractmethod
    def m_get_latency_samples(self) -> int:
        """Return by how many device samples the output lags while the node is active."""
        ...
