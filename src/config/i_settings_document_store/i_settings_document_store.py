"""What a service needs to read and change the settings document."""

from abc import ABC, abstractmethod
from collections.abc import Callable

from src.config.global_settings_model import GlobalSettingsModel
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
        self, change: Callable[[UserSettingsDocument], ServiceResult[UserSettingsDocument]]
    ) -> ServiceResult[UserSettingsDocument]:
        """Change the document in one step and save it; a refused or unsaved change is dropped."""
        ...

    @abstractmethod
    def m_update_global_settings(
        self, patch: dict[str, object]
    ) -> ServiceResult[GlobalSettingsModel]:
        """Update global settings and save them."""
        ...
