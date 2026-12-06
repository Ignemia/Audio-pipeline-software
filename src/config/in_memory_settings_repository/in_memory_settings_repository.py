"""Ephemeral thread-safe in-memory repository for unit tests and --no-persist runs."""

import threading
from pathlib import Path

from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.enums import StorageOrigin
from src.config.i_settings_repository import ISettingsRepository
from src.config.settings_load_outcome import SettingsLoadOutcome
from src.config.storage_constants import StorageConstants
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import ServiceResult, StatusCode


class InMemorySettingsRepository(ISettingsRepository):
    """Ephemeral thread-safe in-memory repository for unit tests and --no-persist runs."""

    def __init__(self, defaults: DefaultSettingsFactory | None = None) -> None:
        """Initialize ephemeral in-memory repository."""
        try:
            self.__m_defaults: DefaultSettingsFactory = (
                defaults if defaults is not None else DefaultSettingsFactory()
            )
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
                            document=self.__m_defaults.s_CreateDefaultDocument(),
                            origin=StorageOrigin.FACTORY_DEFAULTS,
                            source_path=None,
                            migrated=False,
                            warnings=(),
                        ),
                        StorageConstants.MSG_LOADED_DEFAULTS,
                    )
                return ServiceResult.s_Ok(
                    SettingsLoadOutcome(
                        document=self.__m_document.m_clone(),
                        origin=StorageOrigin.MEMORY,
                        source_path=None,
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

    def m_save(self, document: UserSettingsDocument) -> ServiceResult[Path | None]:
        """Store a cloned snapshot in memory."""
        try:
            with self.__m_lock:
                self.__m_document = document.m_clone()
                return ServiceResult.s_Ok(None, StorageConstants.MSG_SAVED_OK)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_SAVE_FAILED}: {exc}", code=StatusCode.ERROR
            )
        finally:
            pass

    def m_exists(self) -> bool:
        """Return True if an in-memory settings snapshot has been saved."""
        try:
            with self.__m_lock:
                return self.__m_document is not None
        except Exception:
            return False
        finally:
            pass

    def m_delete(self) -> ServiceResult[bool]:
        """Clear saved in-memory snapshot."""
        try:
            with self.__m_lock:
                self.__m_document = None
                return ServiceResult.s_Ok(True, StorageConstants.MSG_DELETED_OK)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_DELETE_ERR}: {exc}",
                code=StatusCode.ERROR,
                data=False,
            )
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

