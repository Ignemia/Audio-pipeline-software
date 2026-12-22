"""Capability: nodes that may rest while a gate earlier in the chain is closed."""

from abc import ABC, abstractmethod


class IUpstreamGateAware(ABC):
    """Told before every block what the nearest gate before it did with the same block."""

    @abstractmethod
    def m_set_upstream_gate(self, is_present: bool, is_silent: bool, delay_samples: int) -> bool:
        """is_present: a switched-on gate comes first; delay_samples: nodes between the two."""
        ...
