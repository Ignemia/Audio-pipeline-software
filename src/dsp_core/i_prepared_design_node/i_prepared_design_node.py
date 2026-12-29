"""Capability of nodes that take over new settings between two blocks, but design filters."""

from abc import ABC, abstractmethod
from collections.abc import Mapping


class IPreparedDesignNode(ABC):
    """A node whose filters are designed before the DSP thread takes over the settings."""

    @abstractmethod
    def m_prepare_design(self, params: Mapping[str, object], from_defaults: bool = False) -> bool:
        """Off the DSP thread: design the filters these settings ask for; the node stays as it is.

        Without this call the design is made where the settings are applied. from_defaults: the
        node is put back to its defaults before it takes them. False when a design failed.
        """
        ...
