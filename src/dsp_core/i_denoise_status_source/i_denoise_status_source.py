"""Capability: nodes that can report on their noise removal."""

from abc import ABC, abstractmethod


class IDenoiseStatusSource(ABC):
    """Answers GET /api/denoise/status for the live node."""

    @abstractmethod
    def m_get_denoise_status(self) -> dict[str, object]:
        """Return what runs, how hard it works, and whether a restart is needed."""
        ...
