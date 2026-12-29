"""Capability of nodes that compute a design from their parameters."""

from abc import ABC, abstractmethod


class IDeferrableDesignNode(ABC):
    """Lets several changes in a row end in one design, that of the final settings."""

    @abstractmethod
    def m_defer_design(self) -> bool:
        """Ask for no design until m_resume_design; the last one stays in use."""
        ...

    @abstractmethod
    def m_resume_design(self) -> bool:
        """Design the present settings if they need it; True if that was asked for."""
        ...
