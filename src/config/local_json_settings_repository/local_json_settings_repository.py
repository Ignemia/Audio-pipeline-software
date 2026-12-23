"""Crash-safe local JSON repository using atomic .tmp + fsync + .bak rotation."""

import json
import threading
from pathlib import Path

from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.enums import StorageOrigin
from src.config.i_settings_repository import ISettingsRepository
from src.config.local_json_settings_repository.utils import (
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
                primary_was_corrupt = False

                if self.__m_settings_path.is_file():
                    primary_res = Config_Try_Parse_Settings_File(
                        self.__m_settings_path, self.__m_migrator
                    )
                    primary_data = primary_res.m_get_data()
                    if primary_res.m_is_ok() and primary_data is not None:
                        doc, migrated, raw = primary_data
                        return ServiceResult.s_Ok(
                            SettingsLoadOutcome(
                                document=doc,
                                origin=StorageOrigin.DISK_PRIMARY,
                                source_path=self.__m_settings_path,
                                migrated=migrated,
                                warnings=(),
                                notice=self.__m_upgrade_notice(raw, migrated),
                            ),
                            StorageConstants.MSG_LOADED_PRIMARY,
                        )

                    warnings.append(
                        f"{StorageConstants.PREFIX_PRIMARY_REJECTED}: "
                        f"{primary_res.m_get_message()}"
                    )
                    newer = self.__m_archive.m_set_newer_aside()
                    if newer:
                        return self.__m_load_from_before(newer, warnings)
                    primary_was_corrupt = True
                    quarantined = Config_Quarantine_Corrupt_Primary(self.__m_settings_path)
                    if quarantined is not None:
                        warnings.append(f"{StorageConstants.PREFIX_QUARANTINED} '{quarantined}'")

                if self.__m_backup_path.is_file():
                    bak_res = Config_Try_Parse_Settings_File(
                        self.__m_backup_path, self.__m_migrator
                    )
                    bak_data = bak_res.m_get_data()
                    if bak_res.m_is_ok() and bak_data is not None:
                        doc, migrated, raw = bak_data
                        recovery_msg = (
                            StorageConstants.MSG_LOADED_BACKUP_AFTER_CORRUPT
                            if primary_was_corrupt
                            else StorageConstants.MSG_LOADED_BACKUP_PRIMARY_MISSING
                        )
                        warnings.append(recovery_msg)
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
                    warnings.append(
                        f"{StorageConstants.PREFIX_BACKUP_REJECTED}: {bak_res.m_get_message()}"
                    )

                default_doc = self.__m_defaults.s_CreateDefaultDocument()
                return ServiceResult.s_Ok(
                    SettingsLoadOutcome(
                        document=default_doc,
                        origin=StorageOrigin.FACTORY_DEFAULTS,
                        source_path=None,
                        migrated=False,
                        warnings=tuple(warnings),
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

    def __m_load_from_before(
        self, newer: str, warnings: list[str]
    ) -> ServiceResult[SettingsLoadOutcome]:
        """After going back to this version: use its own last file, else the defaults."""
        try:
            for path in (self.__m_backup_path, *self.__m_archive.m_list_copies()):
                parsed = Config_Try_Parse_Settings_File(path, self.__m_migrator).m_get_data()
                if parsed is None:
                    continue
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
            return ServiceResult.s_Ok(
                SettingsLoadOutcome(
                    document=self.__m_defaults.s_CreateDefaultDocument(),
                    origin=StorageOrigin.FACTORY_DEFAULTS,
                    warnings=tuple(warnings),
                    notice=StorageConstants.MSG_NEWER_DEFAULTS_USED.format(name=newer),
                ),
                StorageConstants.MSG_LOADED_DEFAULTS,
            )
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
                        else:
                            self.__m_archive.m_set_newer_aside()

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

