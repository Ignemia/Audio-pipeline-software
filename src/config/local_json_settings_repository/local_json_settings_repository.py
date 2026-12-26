"""Crash-safe local JSON repository using atomic .tmp + fsync + .bak rotation."""

import json
import threading
from pathlib import Path

from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.enums import StorageOrigin
from src.config.i_settings_repository import ISettingsRepository
from src.config.local_json_settings_repository.utils import (
    Config_Is_Eq_Usable,
    Config_Quarantine_Corrupt_Primary,
    Config_Try_Parse_Settings_File,
    Config_Write_Atomic_Text,
)
from src.config.settings_load_outcome import SettingsLoadOutcome
from src.config.settings_path_resolver import SettingsPathResolver
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.settings_schema_migrator import SettingsSchemaMigrator
from src.config.settings_version_archive import SettingsVersionArchive
from src.config.storage_constants import StorageConstants
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import ServiceResult, StatusCode


class LocalJsonSettingsRepository(ISettingsRepository):
    """Crash-safe local JSON repository using atomic .tmp + fsync + .bak rotation."""

    def __init__(
        self,
        settings_path: Path | None = None,
        config_dir: Path | None = None,
        migrator: SettingsSchemaMigrator | None = None,
        defaults: DefaultSettingsFactory | None = None,
        archive: SettingsVersionArchive | None = None,
    ) -> None:
        """Initialize atomic local JSON settings repository."""
        try:
            if settings_path is not None:
                resolved = settings_path.expanduser().resolve()
            else:
                resolved = SettingsPathResolver.s_ResolveSettingsFile(override_dir=config_dir)

            self.__m_settings_path: Path = resolved
            self.__m_backup_path: Path = Path(
                f"{resolved}{SettingsSchemaConstants.BACKUP_SUFFIX}"
            )
            self.__m_temp_path: Path = Path(f"{resolved}{SettingsSchemaConstants.TEMP_SUFFIX}")
            self.__m_backup_temp_path: Path = Path(
                f"{self.__m_backup_path}{SettingsSchemaConstants.TEMP_SUFFIX}"
            )
            self.__m_migrator: SettingsSchemaMigrator = (
                migrator if migrator is not None else SettingsSchemaMigrator()
            )
            self.__m_defaults: DefaultSettingsFactory = (
                defaults if defaults is not None else DefaultSettingsFactory()
            )
            self.__m_archive: SettingsVersionArchive = archive or SettingsVersionArchive(resolved)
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

    def m_exists(self) -> bool:
        """Return True if primary settings.json exists on disk."""
        try:
            with self.__m_io_lock:
                return self.__m_settings_path.is_file()
        except Exception:
            return False
        finally:
            pass

    def m_load(self) -> ServiceResult[SettingsLoadOutcome]:
        """Load primary settings.json, quarantining corruption and recovering from .bak."""
        try:
            with self.__m_io_lock:
                warnings: list[str] = []
                had_primary = self.__m_settings_path.is_file()
                if had_primary:
                    found = self.__m_load_primary(warnings)
                    if found is not None:
                        return found
                # A primary that was there and gave no result was corrupt.
                found = self.__m_load_backup(warnings, had_primary)
                return found if found is not None else self.__m_load_defaults(warnings)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_READ_ERR}: {exc}", code=StatusCode.ERROR
            )
        finally:
            pass

    def __m_load_primary(
        self, warnings: list[str]
    ) -> ServiceResult[SettingsLoadOutcome] | None:
        """Load settings.json; None when it was corrupt and is quarantined now."""
        try:
            parsed = Config_Try_Parse_Settings_File(self.__m_settings_path, self.__m_migrator)
            data = parsed.m_get_data()
            if parsed.m_is_ok() and data is not None:
                doc, migrated, raw = data
                self.__m_keep_refused_content(doc, raw, warnings)
                return ServiceResult.s_Ok(
                    SettingsLoadOutcome(
                        document=doc,
                        origin=StorageOrigin.DISK_PRIMARY,
                        source_path=self.__m_settings_path,
                        migrated=migrated,
                        warnings=tuple(warnings),
                        notice=self.__m_upgrade_notice(raw, migrated),
                    ),
                    StorageConstants.MSG_LOADED_PRIMARY,
                )

            warnings.append(
                f"{StorageConstants.PREFIX_PRIMARY_REJECTED}: {parsed.m_get_message()}"
            )
            version = self.__m_archive.m_read_newer_version()
            if version:
                # A file that cannot be renamed stays; it is not corrupt and m_save refuses.
                aside = self.__m_archive.m_set_aside(version)
                if aside.m_is_err():
                    warnings.append(aside.m_get_message())
                kept_as = aside.m_get_data() or self.__m_settings_path.name
                return self.__m_load_from_before(kept_as, warnings)
            quarantined = Config_Quarantine_Corrupt_Primary(self.__m_settings_path)
            if quarantined is not None:
                warnings.append(f"{StorageConstants.PREFIX_QUARANTINED} '{quarantined}'")
            return None
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_READ_ERR}: {exc}", code=StatusCode.ERROR
            )
        finally:
            pass

    def __m_load_backup(
        self, warnings: list[str], primary_was_corrupt: bool
    ) -> ServiceResult[SettingsLoadOutcome] | None:
        """Load the .bak file; None when there is no usable one."""
        try:
            if not self.__m_backup_path.is_file():
                return None
            parsed = Config_Try_Parse_Settings_File(self.__m_backup_path, self.__m_migrator)
            data = parsed.m_get_data()
            if not parsed.m_is_ok() or data is None:
                warnings.append(
                    f"{StorageConstants.PREFIX_BACKUP_REJECTED}: {parsed.m_get_message()}"
                )
                return None
            doc, migrated, raw = data
            recovery_msg = (
                StorageConstants.MSG_LOADED_BACKUP_AFTER_CORRUPT
                if primary_was_corrupt
                else StorageConstants.MSG_LOADED_BACKUP_PRIMARY_MISSING
            )
            warnings.append(recovery_msg)
            self.__m_keep_refused_content(doc, raw, warnings)
            return ServiceResult.s_Ok(
                SettingsLoadOutcome(
                    document=doc,
                    origin=StorageOrigin.DISK_BACKUP,
                    source_path=self.__m_backup_path,
                    migrated=migrated,
                    warnings=tuple(warnings),
                    notice=self.__m_upgrade_notice(raw, migrated),
                ),
                recovery_msg,
            )
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_READ_ERR}: {exc}", code=StatusCode.ERROR
            )
        finally:
            pass

    def __m_load_defaults(
        self, warnings: list[str], notice: str = ""
    ) -> ServiceResult[SettingsLoadOutcome]:
        """Return the factory settings; notice tells the user why."""
        try:
            return ServiceResult.s_Ok(
                SettingsLoadOutcome(
                    document=self.__m_defaults.s_CreateDefaultDocument(),
                    origin=StorageOrigin.FACTORY_DEFAULTS,
                    source_path=None,
                    migrated=False,
                    warnings=tuple(warnings),
                    notice=notice,
                ),
                StorageConstants.MSG_LOADED_DEFAULTS,
            )
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_READ_ERR}: {exc}", code=StatusCode.ERROR
            )
        finally:
            pass

    def __m_upgrade_notice(self, raw_text: str, migrated: bool) -> str:
        """Keep a copy of a file that was upgraded; return the note for the user."""
        try:
            return self.__m_archive.m_keep_before_upgrade(raw_text) if migrated else ""
        except Exception:
            return StorageConstants.MSG_UPGRADED_NO_COPY
        finally:
            pass

    def __m_keep_refused_content(
        self, document: UserSettingsDocument, raw_text: str, warnings: list[str]
    ) -> bool:
        """Copy the file when presets or the equalizer in it cannot be used, before a save.

        Returns True when something was refused.
        """
        try:
            refused = False
            if document.m_get_eq_presets().m_get_problems():
                warnings.append(self.__m_archive.m_keep_damaged_presets(raw_text))
                refused = True
            if not Config_Is_Eq_Usable(document):
                warnings.append(self.__m_archive.m_keep_damaged_curve(raw_text))
                refused = True
            return refused
        except Exception:
            warnings.append(StorageConstants.MSG_PRESETS_NOT_KEPT)
            return True
        finally:
            pass

    def __m_load_from_before(
        self, newer: str, warnings: list[str]
    ) -> ServiceResult[SettingsLoadOutcome]:
        """After going back to this version: use its own last file, else the defaults."""
        try:
            for path in (self.__m_backup_path, *self.__m_archive.m_list_copies()):
                parsed = Config_Try_Parse_Settings_File(path, self.__m_migrator).m_get_data()
                if parsed is None:
                    continue
                self.__m_keep_refused_content(parsed[0], parsed[2], warnings)
                return ServiceResult.s_Ok(
                    SettingsLoadOutcome(
                        document=parsed[0],
                        origin=StorageOrigin.DISK_BACKUP,
                        source_path=path,
                        migrated=parsed[1],
                        warnings=tuple(warnings),
                        notice=StorageConstants.MSG_NEWER_OLD_USED.format(name=newer),
                    ),
                    StorageConstants.MSG_LOADED_BACKUP_PRIMARY_MISSING,
                )
            notice = StorageConstants.MSG_NEWER_DEFAULTS_USED.format(name=newer)
            return self.__m_load_defaults(warnings, notice)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_READ_ERR}: {exc}", code=StatusCode.ERROR
            )
        finally:
            pass

    def m_save(self, document: UserSettingsDocument) -> ServiceResult[Path | None]:
        """Atomically persist document to settings.json while rotating valid prior to .bak."""
        try:
            with self.__m_io_lock:
                dir_res = SettingsPathResolver.s_EnsureDirectoryExists(
                    self.__m_settings_path.parent
                )
                if dir_res.m_is_err():
                    return ServiceResult.s_Err(dir_res.m_get_message(), code=dir_res.m_get_code())

                serialized = (
                    json.dumps(document.m_to_dict(), indent=SettingsSchemaConstants.JSON_INDENT)
                    + StorageConstants.LINE_NEWLINE
                )

                try:
                    if self.__m_settings_path.is_file():
                        existing_res = Config_Try_Parse_Settings_File(
                            self.__m_settings_path, self.__m_migrator
                        )
                        existing_data = existing_res.m_get_data()
                        if existing_res.m_is_ok() and existing_data is not None:
                            _doc, _migrated, existing_text = existing_data
                            Config_Write_Atomic_Text(
                                self.__m_backup_temp_path,
                                self.__m_backup_path,
                                existing_text,
                            )
                        elif version := self.__m_archive.m_read_newer_version():
                            aside = self.__m_archive.m_set_aside(version)
                            if aside.m_is_err():
                                return ServiceResult.s_Err(
                                    f"{StorageConstants.MSG_SAVE_FAILED}: {aside.m_get_message()}",
                                    code=StatusCode.ERROR,
                                )

                    Config_Write_Atomic_Text(
                        self.__m_temp_path, self.__m_settings_path, serialized
                    )
                    return ServiceResult.s_Ok(self.__m_settings_path, StorageConstants.MSG_SAVED_OK)
                except OSError as exc:
                    return ServiceResult.s_Err(
                        f"{StorageConstants.MSG_SAVE_FAILED}: {exc}",
                        code=StatusCode.ERROR,
                    )
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_SAVE_FAILED}: {exc}",
                code=StatusCode.ERROR,
            )
        finally:
            pass

    def m_delete(self) -> ServiceResult[bool]:
        """Remove primary, backup, and temporary settings files from disk."""
        try:
            with self.__m_io_lock:
                try:
                    for target in (
                        self.__m_settings_path,
                        self.__m_backup_path,
                        self.__m_temp_path,
                        self.__m_backup_temp_path,
                    ):
                        if target.exists():
                            target.unlink()
                    return ServiceResult.s_Ok(True, StorageConstants.MSG_DELETED_OK)
                except OSError as exc:
                    return ServiceResult.s_Err(
                        f"{StorageConstants.MSG_DELETE_ERR}: {exc}",
                        code=StatusCode.ERROR,
                        data=False,
                    )
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_DELETE_ERR}: {exc}",
                code=StatusCode.ERROR,
                data=False,
            )
        finally:
            pass

