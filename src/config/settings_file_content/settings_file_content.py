"""What one readable settings file held."""

from src.config.parsed_settings import ParsedSettings
from src.config.user_settings_document import UserSettingsDocument


class SettingsFileContent:
    """Immutable result of reading a settings file: what it held and its text."""

    def __init__(self, parsed: ParsedSettings, raw_text: str) -> None:
        """raw_text is the file as it is on disk, before any upgrade."""
        try:
            self.__m_parsed: ParsedSettings = parsed
            self.__m_raw_text: str = raw_text
        except Exception as exc:
            raise ValueError("Failed to initialize SettingsFileContent") from exc
        finally:
            pass

    def m_get_document(self) -> UserSettingsDocument:
        """Return the parsed document."""
        try:
            return self.__m_parsed.m_get_document()
        except Exception as exc:
            raise RuntimeError("Failed to read the settings document") from exc
        finally:
            pass

    def m_get_refused(self) -> tuple[str, ...]:
        """Return the parts of the file that got a default, without the equalizer presets."""
        try:
            return self.__m_parsed.m_get_refused()
        except Exception as exc:
            raise RuntimeError("Failed to read the refused parts") from exc
        finally:
            pass

    def m_get_notes(self) -> tuple[str, ...]:
        """Return what the user should know about values that were replaced."""
        try:
            return self.__m_parsed.m_get_notes()
        except Exception as exc:
            raise RuntimeError("Failed to read the notes") from exc
        finally:
            pass

    def m_was_migrated(self) -> bool:
        """Return True when the file has older content that must be saved again."""
        try:
            return self.__m_parsed.m_was_upgraded()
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
