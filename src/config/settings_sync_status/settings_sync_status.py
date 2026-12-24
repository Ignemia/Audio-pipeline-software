"""Immutable snapshot describing local settings persistence health and counters."""

from src.config.enums import StorageOrigin
from src.config.state_store_json_keys import StateStoreJsonKeys


class SettingsSyncStatus:
    """Immutable snapshot describing local settings persistence health and counters."""

    def __init__(
        self,
        storage_location: str,
        origin: StorageOrigin,
        dirty: bool,
        last_saved_iso: str,
        revision: int,
        save_count: int,
        warnings: tuple[str, ...] = (),
        notice: str = "",
    ) -> None:
        """Initialize settings synchronization status snapshot."""
        try:
            self.__m_storage_location: str = storage_location
            self.__m_origin: StorageOrigin = origin
            self.__m_dirty: bool = dirty
            self.__m_last_saved_iso: str = last_saved_iso
            self.__m_revision: int = revision
            self.__m_save_count: int = save_count
            self.__m_warnings: tuple[str, ...] = warnings
            self.__m_notice: str = notice
        except Exception as exc:
            raise ValueError("Failed to initialize SettingsSyncStatus") from exc
        finally:
            pass

    def m_get_storage_location(self) -> str:
        """Return storage path or URI."""
        try:
            return self.__m_storage_location
        except Exception:
            return ""
        finally:
            pass

    def m_get_origin(self) -> StorageOrigin:
        """Return load origin enum."""
        try:
            return self.__m_origin
        except Exception:
            return StorageOrigin.FACTORY_DEFAULTS
        finally:
            pass

    def m_is_dirty(self) -> bool:
        """Return True if un-flushed layout changes are pending."""
        try:
            return self.__m_dirty
        except Exception:
            return False
        finally:
            pass

    def m_get_last_saved_iso(self) -> str:
        """Return ISO-8601 timestamp of last save."""
        try:
            return self.__m_last_saved_iso
        except Exception:
            return ""
        finally:
            pass

    def m_get_revision(self) -> int:
        """Return monotonic in-memory mutation counter."""
        try:
            return self.__m_revision
        except Exception:
            return 0
        finally:
            pass

    def m_get_save_count(self) -> int:
        """Return number of completed repository saves."""
        try:
            return self.__m_save_count
        except Exception:
            return 0
        finally:
            pass

    def m_get_warnings(self) -> tuple[str, ...]:
        """Return startup recovery or device fallback warnings."""
        try:
            return self.__m_warnings
        except Exception:
            return ()
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize sync status for GET /api/settings and GET /api/state."""
        try:
            return {
                StateStoreJsonKeys.STORAGE_LOCATION: self.__m_storage_location,
                StateStoreJsonKeys.ORIGIN: self.__m_origin.value,
                StateStoreJsonKeys.DIRTY: self.__m_dirty,
                StateStoreJsonKeys.LAST_SAVED_ISO: self.__m_last_saved_iso,
                StateStoreJsonKeys.REVISION: self.__m_revision,
                StateStoreJsonKeys.SAVE_COUNT: self.__m_save_count,
                StateStoreJsonKeys.WARNINGS: list(self.__m_warnings),
                StateStoreJsonKeys.NOTICE: self.__m_notice,
            }
        except Exception:
            return {}
        finally:
            pass

