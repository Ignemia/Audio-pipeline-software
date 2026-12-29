"""What a service needs to read and change the settings document."""

from abc import abstractmethod
from collections.abc import Callable

from src.config.enums import SettingsSaving
from src.config.i_settings_reader import ISettingsReader
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import ServiceResult


class ISettingsDocumentStore(ISettingsReader):
    """Also change the settings document in one saved step."""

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
