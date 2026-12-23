"""Capability: nodes that can report on their noise removal."""

from abc import ABC, abstractmethod


class IDenoiseStatusSource(ABC):
    """Answers GET /api/denoise/status for the live node."""

    @abstractmethod
    def m_retry_load_after_download(self) -> bool:
        """Allow another load when the missing model has been downloaded meanwhile."""
        ...

    @abstractmethod
    def m_publish_denoise_status(self) -> dict[str, object]:
        """Return what runs and whether a restart is needed; copy it into the telemetry."""
        ...

    @abstractmethod
    def m_set_restart_problem(self, message: str) -> bool:
        """Say why a needed restart did not happen; an empty message clears it."""
        ...
