"""Abstract repository contract decoupling state store from storage medium."""

from abc import ABC, abstractmethod
from pathlib import Path

from src.config.settings_load_outcome import SettingsLoadOutcome
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import ServiceResult


class ISettingsRepository(ABC):
    """Abstract repository contract decoupling state store from storage medium."""

    @abstractmethod
    def m_load(self) -> ServiceResult[SettingsLoadOutcome]:
        """Load settings document from storage, recovering or defaulting safely."""
        ...

    @abstractmethod
    def m_save(self, document: UserSettingsDocument) -> ServiceResult[Path | None]:
        """Persist settings document cleanly and atomically."""
        ...

    @abstractmethod
    def m_exists(self) -> bool:
        """Return True if a persisted settings payload currently exists."""
        ...

    @abstractmethod
    def m_delete(self) -> ServiceResult[bool]:
        """Delete persisted settings payload from storage."""
        ...

    @abstractmethod
    def m_get_location_descriptor(self) -> str:
        """Return human-readable storage path or URI."""
        ...

