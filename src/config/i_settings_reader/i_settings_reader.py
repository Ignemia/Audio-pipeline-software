"""What a class needs that only looks at the settings."""

from abc import ABC, abstractmethod

from src.config.settings_sync_status import SettingsSyncStatus
from src.config.user_settings_document import UserSettingsDocument


class ISettingsReader(ABC):
    """Read the settings document and whether it is saved."""

    @abstractmethod
    def m_get_document_snapshot(self) -> UserSettingsDocument:
        """Return the active document; it cannot be changed."""
        ...

    @abstractmethod
    def m_get_state_dict(self) -> dict[str, object]:
        """Return the active document as it is written to the file."""
        ...

    @abstractmethod
    def m_get_sync_status(self) -> SettingsSyncStatus:
        """Return where the settings are saved, whether they are, and what the user should know."""
        ...
