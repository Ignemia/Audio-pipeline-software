"""What a node kind says about its parameters without being built."""

from abc import ABC, abstractmethod

from src.dsp_core.service_result import ServiceResult


class INodeParameterRules(ABC):
    """Registered next to NodeMeta, so host code never needs the classes inside a node."""

    @abstractmethod
    def m_get_defaults(self) -> dict[str, object]:
        """Return a new copy of the default parameters."""
        ...

    @abstractmethod
    def m_check_together(self, params: dict[str, object]) -> ServiceResult[bool]:
        """Check values that depend on each other; values left out count as the defaults."""
        ...

    @abstractmethod
    def m_get_chosen_values(self, params: dict[str, object]) -> dict[str, object]:
        """Return the values of other parameters that the choices in params bring along.

        Only those that the node does not take by itself when params are applied after older values.
        """
        ...
