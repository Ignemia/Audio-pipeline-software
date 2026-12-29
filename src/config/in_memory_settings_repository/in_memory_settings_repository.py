"""Ephemeral thread-safe in-memory repository for unit tests and --no-persist runs."""

import threading

from src.config.default_document_source import DefaultDocumentSource
from src.config.enums import StorageOrigin
from src.config.i_settings_repository import ISettingsRepository
from src.config.settings_load_outcome import SettingsLoadOutcome
from src.config.settings_save_outcome import SettingsSaveOutcome
from src.config.storage_constants import StorageConstants
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import ServiceResult, StatusCode


class InMemorySettingsRepository(ISettingsRepository):
    """Ephemeral thread-safe in-memory repository for unit tests and --no-persist runs."""

    def __init__(self, defaults: DefaultDocumentSource | None = None) -> None:
        """defaults makes the document of a start; nothing was saved before it."""
        try:
            self.__m_defaults: DefaultDocumentSource = defaults or DefaultDocumentSource()
            self.__m_document: UserSettingsDocument | None = None
            self.__m_lock: threading.RLock = threading.RLock()
        except Exception as exc:
            raise ValueError("Failed to initialize InMemorySettingsRepository") from exc
        finally:
            pass

    def m_load(self) -> ServiceResult[SettingsLoadOutcome]:
        """Return saved in-memory clone or factory defaults."""
        try:
            with self.__m_lock:
                if self.__m_document is None:
                    return ServiceResult.s_Ok(
                        SettingsLoadOutcome(
                            document=self.__m_defaults.m_create(),
                            origin=StorageOrigin.FACTORY_DEFAULTS,
                            migrated=False,
                            warnings=(),
                        ),
                        StorageConstants.MSG_LOADED_DEFAULTS,
                    )
                return ServiceResult.s_Ok(
                    SettingsLoadOutcome(
                        document=self.__m_document,
                        origin=StorageOrigin.MEMORY,
                        migrated=False,
                        warnings=(),
                    ),
                    StorageConstants.MSG_LOADED_MEMORY,
                )
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_READ_ERR}: {exc}", code=StatusCode.ERROR
            )
        finally:
            pass

    def m_save(self, document: UserSettingsDocument) -> ServiceResult[SettingsSaveOutcome]:
        """Store the snapshot in memory."""
        try:
            with self.__m_lock:
                self.__m_document = document
                return ServiceResult.s_Ok(SettingsSaveOutcome(), StorageConstants.MSG_SAVED_OK)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_SAVE_FAILED}: {exc}", code=StatusCode.ERROR
            )
        finally:
            pass

    def m_keep_before_repair(self) -> str:
        """Return no note: there is no file to keep."""
        try:
            return ""
        except Exception:
            raise
        finally:
            pass

    def m_get_location_descriptor(self) -> str:
        """Return memory URI descriptor."""
        try:
            return StorageConstants.MEMORY_LOCATION
        except Exception:
            return ""
        finally:
            pass
