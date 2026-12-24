"""Immutable descriptor returned by ISettingsRepository.m_load()."""

from pathlib import Path

from src.config.enums import StorageOrigin
from src.config.storage_json_keys import StorageJsonKeys
from src.config.user_settings_document import UserSettingsDocument


class SettingsLoadOutcome:
    """Immutable descriptor returned by ISettingsRepository.m_load()."""

    def __init__(
        self,
        document: UserSettingsDocument,
        origin: StorageOrigin,
        source_path: Path | None = None,
        migrated: bool = False,
        warnings: tuple[str, ...] = (),
        notice: str = "",
    ) -> None:
        """notice is shown to the user once (upgraded settings, or a newer app's file)."""
        try:
            self.__m_document: UserSettingsDocument = document
            self.__m_origin: StorageOrigin = origin
            self.__m_source_path: Path | None = source_path
            self.__m_migrated: bool = migrated
            self.__m_warnings: tuple[str, ...] = warnings
            self.__m_notice: str = notice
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

    def m_get_source_path(self) -> Path | None:
        """Return filesystem Path if loaded from disk, else None."""
        try:
            return self.__m_source_path
        except Exception:
            return None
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

    def m_get_notice(self) -> str:
        """Return what the user should know about this load, or an empty string."""
        try:
            return self.__m_notice
        except Exception:
            return ""
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize load outcome metadata."""
        try:
            return {
                StorageJsonKeys.ORIGIN: self.__m_origin.value,
                StorageJsonKeys.SOURCE_PATH: (
                    str(self.__m_source_path) if self.__m_source_path is not None else None
                ),
                StorageJsonKeys.MIGRATED: self.__m_migrated,
                StorageJsonKeys.WARNINGS: list(self.__m_warnings),
            }
        except Exception:
            return {}
        finally:
            pass

