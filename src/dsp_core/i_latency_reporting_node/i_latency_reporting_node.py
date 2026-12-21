"""Capability: nodes whose output lags their input by a known number of samples."""

from abc import ABC, abstractmethod


class ILatencyReportingNode(ABC):
    """A node with lookahead; the graph uses its latency to align branches that meet."""

    @abstractmethod
    def m_get_latency_samples(self) -> int:
        """Return how many samples the output lags the input while the node is active."""
        ...
