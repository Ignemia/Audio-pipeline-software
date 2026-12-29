"""Crash-safe local JSON repository with atomic writes, fsync and .bak rotation."""

import threading
from pathlib import Path

from src.config.default_document_source import DefaultDocumentSource
from src.config.i_settings_repository import ISettingsRepository
from src.config.local_json_settings_repository.utils import (
    Config_Encode_Document,
    Config_Write_Atomic_Text,
)
from src.config.settings_file_loader import SettingsFileLoader
from src.config.settings_file_probe import SettingsFileProbe
from src.config.settings_file_reader import SettingsFileReader
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_load_outcome import SettingsLoadOutcome
from src.config.settings_path_resolver import SettingsPathResolver
from src.config.settings_save_outcome import SettingsSaveOutcome
from src.config.settings_version_archive import SettingsVersionArchive
from src.config.storage_constants import StorageConstants
from src.config.user_settings_document import UserSettingsDocument
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode


class LocalJsonSettingsRepository(ISettingsRepository):
    """Crash-safe local JSON repository with atomic writes, fsync and .bak rotation."""

    def __init__(
        self, config_dir: Path | None = None, defaults: DefaultDocumentSource | None = None
    ) -> None:
        """defaults makes the document of a start without a usable file."""
        try:
            resolved = SettingsPathResolver.s_ResolveSettingsFile(override_dir=config_dir)

            self.__m_settings_path: Path = resolved
            self.__m_backup_path: Path = Path(
                f"{resolved}{StorageConstants.BACKUP_SUFFIX}"
            )
            self.__m_known_text: str | None = None  # what this app last read or wrote
            self.__m_is_outside_kept: bool = False
            self.__m_may_backup_be_old: bool = True  # the only place of an old text without copy
            self.__m_archive: SettingsVersionArchive = SettingsVersionArchive(resolved)
            self.__m_loader: SettingsFileLoader = SettingsFileLoader(
                resolved,
                self.__m_backup_path,
                self.__m_archive,
                defaults or DefaultDocumentSource(),
            )
            self.__m_io_lock: threading.RLock = threading.RLock()
        except Exception as exc:
            raise ValueError("Failed to initialize LocalJsonSettingsRepository") from exc
        finally:
            pass

    def m_get_settings_path(self) -> Path:
        """Return primary settings.json path."""
        try:
            return self.__m_settings_path
        except Exception as exc:
            raise RuntimeError("Failed to get settings path") from exc
        finally:
            pass

    def m_get_backup_path(self) -> Path:
        """Return backup settings.json.bak path."""
        try:
            return self.__m_backup_path
        except Exception as exc:
            raise RuntimeError("Failed to get backup path") from exc
        finally:
            pass

    def m_get_location_descriptor(self) -> str:
        """Return string representation of primary settings.json path."""
        try:
            return str(self.__m_settings_path)
        except Exception:
            return ""
        finally:
            pass

    def m_load(self) -> ServiceResult[SettingsLoadOutcome]:
        """Load primary settings.json, quarantining corruption and recovering from .bak.

        A file that cannot be read may be good: it stays as it is, and the load is an error.
        """
        try:
            with self.__m_io_lock:
                loaded = self.__m_loader.m_load()
                text = self.__m_loader.m_get_primary_text()
                if text is not None:
                    self.__m_known_text = text
                return loaded
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StorageConstants.MSG_READ_ERR
            )
        finally:
            pass

    def m_keep_before_repair(self) -> str:
        """Copy the file as last read or written, before refused values are removed from it."""
        try:
            with self.__m_io_lock:
                if self.__m_known_text is None:
                    return ""
                return SettingsVersionArchive.s_DescribeCopy(
                    self.__m_archive.m_keep_refused_values(self.__m_known_text),
                    StorageConstants.MSG_REFUSED_KEPT,
                    StorageConstants.MSG_REFUSED_NOT_KEPT,
                )
        except Exception:
            return StorageConstants.MSG_REFUSED_NOT_KEPT
        finally:
            pass

    def m_save(self, document: UserSettingsDocument) -> ServiceResult[SettingsSaveOutcome]:
        """Atomically persist document to settings.json while rotating valid prior to .bak.

        A file that this app cannot use is renamed first. The notice says so. One that cannot
        be read stays, and the save is an error.
        """
        try:
            with self.__m_io_lock:
                saved = document.m_to_dict()
                if SettingsJsonKeys.SCHEMA_VERSION not in saved:
                    return ServiceResult.s_Err(
                        f"{StorageConstants.MSG_SAVE_FAILED}: {StorageConstants.MSG_INCOMPLETE}",
                        code=StatusCode.INVALID_PARAMETER,
                    )
                encoding = Config_Encode_Document(saved)
                serialized = encoding.m_get_data()
                if encoding.m_is_err() or serialized is None:
                    return encoding.m_as_error()

                notice = ""
                if SettingsFileProbe.s_IsFile(self.__m_settings_path):
                    kept = self.__m_keep_existing()
                    if kept.m_is_err():
                        return kept.m_as_error()
                    notice = kept.m_get_message()
                Config_Write_Atomic_Text(self.__m_settings_path, serialized)
                self.__m_known_text = serialized
                outcome = SettingsSaveOutcome(notice)
                return ServiceResult.s_Ok(outcome, StorageConstants.MSG_SAVED_OK)
        except Exception as exc:
            return LoggedFailure.s_Answer(
                StorageConstants.MSG_SAVE_REFUSED, exc, RuntimeEventCategory.SETTINGS
            )
        finally:
            pass

    def __m_keep_existing(self) -> ServiceResult[bool]:
        """Keep the settings file before it is replaced; the message is the notice of the save."""
        try:
            parsed = SettingsFileReader.s_Read(self.__m_settings_path)
            content = parsed.m_get_data()
            if content is None and parsed.m_get_code() == StatusCode.ERROR:
                return ServiceResult.s_Err(
                    f"{StorageConstants.MSG_SAVE_FAILED}: {parsed.m_get_message()}",
                    code=StatusCode.ERROR,
                )
            if content is None:
                return self.__m_move_unusable()
            raw = content.m_get_raw_text()
            is_from_outside = raw != self.__m_known_text
            message = ""
            # Once per run: two running copies would else leave a file at every save.
            if is_from_outside and not self.__m_is_outside_kept:
                copy = self.__m_archive.m_keep_changed_outside(raw)
                self.__m_is_outside_kept = copy.m_is_ok()
                message = SettingsVersionArchive.s_DescribeCopy(
                    copy, StorageConstants.MSG_OUTSIDE_KEPT, StorageConstants.MSG_OUTSIDE_NOT_KEPT
                )
            if self.__m_keep_old_backup():
                Config_Write_Atomic_Text(self.__m_backup_path, raw)
                # One from outside is not looked at again, for the same reason as above.
                self.__m_may_backup_be_old = content.m_was_migrated() and not is_from_outside
            return ServiceResult.s_Ok(True, message)
        except Exception as exc:
            return LoggedFailure.s_Answer(
                StorageConstants.MSG_SAVE_REFUSED, exc, RuntimeEventCategory.SETTINGS
            )
        finally:
            pass

    def __m_keep_old_backup(self) -> bool:
        """Copy a .bak file of an earlier version, if the copy at the load failed.

        False: it still has no copy, so it must not be replaced.
        """
        try:
            if not self.__m_may_backup_be_old or not SettingsFileProbe.s_IsFile(
                self.__m_backup_path
            ):
                return True
            content = SettingsFileReader.s_Read(self.__m_backup_path).m_get_data()
            if content is None or not content.m_was_migrated():
                return True
            return self.__m_archive.m_keep_before_upgrade(content.m_get_raw_text()).m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def __m_move_unusable(self) -> ServiceResult[bool]:
        """Rename a settings file of a newer app or a corrupt one, so that it is not replaced."""
        try:
            version = self.__m_archive.m_read_newer_version()
            aside = self.__m_archive.m_move_unusable(version)
            if aside.m_is_err():
                return ServiceResult.s_Err(
                    f"{StorageConstants.MSG_SAVE_FAILED}: {aside.m_get_message()}",
                    code=StatusCode.ERROR,
                )
            if version:
                return ServiceResult.s_Ok(True, "")
            return ServiceResult.s_Ok(
                True, StorageConstants.MSG_REPLACED_UNREADABLE.format(name=aside.m_get_data())
            )
        except Exception as exc:
            return LoggedFailure.s_Answer(
                StorageConstants.MSG_SAVE_REFUSED, exc, RuntimeEventCategory.SETTINGS
            )
        finally:
            pass
