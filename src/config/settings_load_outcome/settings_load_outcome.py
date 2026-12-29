"""Immutable descriptor returned by ISettingsRepository.m_load()."""

from src.config.enums import StorageOrigin
from src.config.user_settings_document import UserSettingsDocument


class SettingsLoadOutcome:
    """Immutable descriptor returned by ISettingsRepository.m_load()."""

    def __init__(
        self,
        document: UserSettingsDocument,
        origin: StorageOrigin,
        migrated: bool = False,
        warnings: tuple[str, ...] = (),
        notice: str = "",
        notice_needs_save: bool = False,
    ) -> None:
        """notice is shown to the user once (upgraded settings, or a newer app's file).

        notice_needs_save: the notice is only true once the document is saved.
        """
        try:
            self.__m_document: UserSettingsDocument = document
            self.__m_origin: StorageOrigin = origin
            self.__m_migrated: bool = migrated
            self.__m_warnings: tuple[str, ...] = warnings
            self.__m_notice: str = notice
            self.__m_notice_needs_save: bool = notice_needs_save
        except Exception as exc:
            raise ValueError("Failed to initialize SettingsLoadOutcome") from exc
        finally:
            pass

    def m_get_document(self) -> UserSettingsDocument:
        """Return loaded UserSettingsDocument."""
        try:
            return self.__m_document
        except Exception as exc:
            raise RuntimeError("Failed to read loaded UserSettingsDocument") from exc
        finally:
            pass

    def m_get_origin(self) -> StorageOrigin:
        """Return StorageOrigin enum indicating how settings were obtained."""
        try:
            return self.__m_origin
        except Exception:
            return StorageOrigin.FACTORY_DEFAULTS
        finally:
            pass

    def m_was_migrated(self) -> bool:
        """Return True if an older schema version was upgraded during load."""
        try:
            return self.__m_migrated
        except Exception:
            return False
        finally:
            pass

    def m_get_warnings(self) -> tuple[str, ...]:
        """Return non-fatal recovery or migration warning strings."""
        try:
            return self.__m_warnings
        except Exception:
            return ()
        finally:
            pass

    def m_is_notice_for_save(self) -> bool:
        """Return True when the notice must not be shown unless the document was saved."""
        try:
            return self.__m_notice_needs_save
        except Exception:
            return False
        finally:
            pass

    def m_get_notice(self) -> str:
        """Return what the user should know about this load, or an empty string."""
        try:
            return self.__m_notice
        except Exception:
            return ""
        finally:
            pass
