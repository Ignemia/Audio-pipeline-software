"""Capability of nodes with parameters that are only valid together."""

from abc import ABC, abstractmethod


class ILinkedParameterNode(ABC):
    """Nodes without this capability accept each parameter on its own.

    Whether the values fit together is answered by m_validate_parameter_batch.
    """

    @abstractmethod
    def m_get_linked_parameter_keys(self) -> tuple[str, ...]:
        """Return the keys the node can only take together: all of them fit, or none is used."""
        ...
