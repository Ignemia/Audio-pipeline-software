"""Abstract repository contract decoupling state store from storage medium."""

from abc import ABC, abstractmethod

from src.config.settings_load_outcome import SettingsLoadOutcome
from src.config.settings_save_outcome import SettingsSaveOutcome
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import ServiceResult


class ISettingsRepository(ABC):
    """Abstract repository contract decoupling state store from storage medium."""

    @abstractmethod
    def m_load(self) -> ServiceResult[SettingsLoadOutcome]:
        """Load settings document from storage, recovering or defaulting safely."""
        ...

    @abstractmethod
    def m_save(self, document: UserSettingsDocument) -> ServiceResult[SettingsSaveOutcome]:
        """Persist the document atomically; the outcome holds what the user should know."""
        ...

    @abstractmethod
    def m_keep_before_repair(self) -> str:
        """Keep a copy of what is stored, before values the app refused are removed from it.

        Returns the note for the user; empty when nothing is stored.
        """
        ...

    @abstractmethod
    def m_get_location_descriptor(self) -> str:
        """Return human-readable storage path or URI."""
        ...
