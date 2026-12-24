"""Capability: nodes that gate the voice and can tell when nothing gets through."""

from abc import ABC, abstractmethod


class IGateStateSource(ABC):
    """A gate whose state later nodes may use to rest."""

    @abstractmethod
    def m_is_output_silent(self) -> bool:
        """Return True when the whole last block was held at a silent closed level."""
        ...
