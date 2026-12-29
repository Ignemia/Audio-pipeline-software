"""What a service needs to read and change the settings document."""

from abc import ABC, abstractmethod
from collections.abc import Callable

from src.config.enums import SettingsSaving
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import ServiceResult


class ISettingsDocumentStore(ABC):
    """Read the settings document and change it in one saved step."""

    @abstractmethod
    def m_get_document_snapshot(self) -> UserSettingsDocument:
        """Return the active document; it cannot be changed."""
        ...

    @abstractmethod
    def m_update_document(
        self,
        change: Callable[[UserSettingsDocument], ServiceResult[UserSettingsDocument]],
        saving: SettingsSaving = SettingsSaving.NOW,
    ) -> ServiceResult[UserSettingsDocument]:
        """Change the document in one step and save it; a refused change changes nothing.

        SettingsDocumentEditor has the changes; saving says when the file is written.
        """
        ...
