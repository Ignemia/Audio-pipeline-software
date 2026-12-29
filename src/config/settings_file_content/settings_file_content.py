"""What one readable settings file held."""

from src.config.user_settings_document import UserSettingsDocument


class SettingsFileContent:
    """Immutable result of reading a settings file: document, upgrade flag and text."""

    def __init__(self, document: UserSettingsDocument, migrated: bool, raw_text: str) -> None:
        """raw_text is the file as it is on disk, before any upgrade."""
        try:
            self.__m_document: UserSettingsDocument = document
            self.__m_migrated: bool = migrated
            self.__m_raw_text: str = raw_text
        except Exception as exc:
            raise ValueError("Failed to initialize SettingsFileContent") from exc
        finally:
            pass

    def m_get_document(self) -> UserSettingsDocument:
        """Return the parsed document."""
        try:
            return self.__m_document
        except Exception as exc:
            raise RuntimeError("Failed to read the settings document") from exc
        finally:
            pass

    def m_was_migrated(self) -> bool:
        """Return True when the file has an older schema version."""
        try:
            return self.__m_migrated
        except Exception as exc:
            raise RuntimeError("Failed to read the upgrade flag") from exc
        finally:
            pass

    def m_get_raw_text(self) -> str:
        """Return the text of the file."""
        try:
            return self.__m_raw_text
        except Exception as exc:
            raise RuntimeError("Failed to read the settings text") from exc
        finally:
            pass
