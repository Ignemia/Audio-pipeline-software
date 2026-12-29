"""Crash-safe local JSON repository with atomic writes, fsync and .bak rotation."""

import threading
from pathlib import Path

from src.config.default_document_source import DefaultDocumentSource
from src.config.enums import StorageOrigin
from src.config.i_settings_repository import ISettingsRepository
from src.config.local_json_settings_repository.utils import (
    Config_Describe_Copy,
    Config_Encode_Document,
    Config_Join_Notes,
    Config_Write_Atomic_Text,
)
from src.config.settings_file_content import SettingsFileContent
from src.config.settings_file_probe import SettingsFileProbe
from src.config.settings_file_reader import SettingsFileReader
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_load_outcome import SettingsLoadOutcome
from src.config.settings_path_resolver import SettingsPathResolver
from src.config.settings_save_outcome import SettingsSaveOutcome
from src.config.settings_version_archive import SettingsVersionArchive
from src.config.storage_constants import StorageConstants
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import ServiceResult, StatusCode


class LocalJsonSettingsRepository(ISettingsRepository):
    """Crash-safe local JSON repository with atomic writes, fsync and .bak rotation."""

    def __init__(
        self, config_dir: Path | None = None, defaults: DefaultDocumentSource | None = None
    ) -> None:
        """defaults makes the document of a start without a usable file."""
        try:
            self.__m_defaults: DefaultDocumentSource = defaults or DefaultDocumentSource()
            resolved = SettingsPathResolver.s_ResolveSettingsFile(override_dir=config_dir)

            self.__m_settings_path: Path = resolved
            self.__m_backup_path: Path = Path(
                f"{resolved}{StorageConstants.BACKUP_SUFFIX}"
            )
            self.__m_known_text: str | None = None  # what this app last read or wrote
            self.__m_is_outside_kept: bool = False
            self.__m_archive: SettingsVersionArchive = SettingsVersionArchive(resolved)
            self.__m_backup_archive: SettingsVersionArchive = SettingsVersionArchive(
                self.__m_backup_path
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
                warnings: list[str] = []
                damaged = ""
                if SettingsFileProbe.s_IsFile(self.__m_settings_path):
                    primary = self.__m_load_primary(warnings)
                    if not isinstance(primary, str):
                        return primary
                    damaged = primary
                found = self.__m_load_backup(warnings, damaged)
                if found is not None:
                    return found
                notice = StorageConstants.MSG_DAMAGED_DEFAULTS_USED.format(name=damaged)
                return self.__m_load_defaults(warnings, notice if damaged else "")
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_READ_ERR}: {exc}", code=StatusCode.ERROR
            )
        finally:
            pass

    def __m_load_primary(
        self, warnings: list[str]
    ) -> ServiceResult[SettingsLoadOutcome] | str:
        """Load settings.json, or return the name under which the corrupt file is kept."""
        try:
            parsed = SettingsFileReader.s_Read(self.__m_settings_path)
            content = parsed.m_get_data()
            if parsed.m_is_ok() and content is not None:
                migrated, raw = content.m_was_migrated(), content.m_get_raw_text()
                self.__m_known_text = raw
                return ServiceResult.s_Ok(
                    SettingsLoadOutcome(
                        document=content.m_get_document(),
                        origin=StorageOrigin.DISK_PRIMARY,
                        migrated=migrated,
                        notice=self.__m_keep_refused_content(content, warnings),
                        warnings=tuple(warnings),
                        notice_after_save=self.__m_keep_before_upgrade(raw, migrated),
                    ),
                    StorageConstants.MSG_LOADED_PRIMARY,
                )

            warnings.append(
                f"{StorageConstants.PREFIX_PRIMARY_REJECTED}: {parsed.m_get_message()}"
            )
            if parsed.m_get_code() == StatusCode.ERROR or self.__m_is_backup_held(warnings):
                return self.c_RefuseLoad(warnings)  # nothing is renamed: the next start repeats it
            version = self.__m_archive.m_read_newer_version()
            if version:
                # A file that cannot be renamed stays; it is not corrupt and m_save refuses.
                aside = self.__m_archive.m_set_aside(version)
                if aside.m_is_err():
                    warnings.append(aside.m_get_message())
                kept_as = aside.m_get_data() or self.__m_settings_path.name
                return self.__m_load_from_before(kept_as, warnings)
            quarantined = self.__m_archive.m_quarantine_corrupt()
            warnings.append(
                quarantined.m_get_message()  # it stays, and m_save refuses to replace it
                or f"{StorageConstants.PREFIX_QUARANTINED} '{quarantined.m_get_data()}'"
            )
            return quarantined.m_get_data() or self.__m_settings_path.name
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_READ_ERR}: {exc}", code=StatusCode.ERROR
            )
        finally:
            pass

    def __m_is_backup_held(self, warnings: list[str]) -> bool:
        """Return True, and add the reason, when there is a .bak file that cannot be read."""
        try:
            if not SettingsFileProbe.s_IsFile(self.__m_backup_path):
                return False
            parsed = SettingsFileReader.s_Read(self.__m_backup_path)
            is_held = parsed.m_get_code() == StatusCode.ERROR
            if is_held:
                warnings.append(
                    f"{StorageConstants.PREFIX_BACKUP_REJECTED}: {parsed.m_get_message()}"
                )
            return is_held
        except Exception:
            raise
        finally:
            pass

    def __m_load_backup(
        self, warnings: list[str], damaged: str
    ) -> ServiceResult[SettingsLoadOutcome] | None:
        """Load the .bak file; None when there is no usable one.

        damaged names the corrupt settings.json, empty when there was none.
        """
        try:
            if not SettingsFileProbe.s_IsFile(self.__m_backup_path):
                return None
            parsed = SettingsFileReader.s_Read(self.__m_backup_path)
            content = parsed.m_get_data()
            if not parsed.m_is_ok() or content is None:
                warnings.append(
                    f"{StorageConstants.PREFIX_BACKUP_REJECTED}: {parsed.m_get_message()}"
                )
                is_held = parsed.m_get_code() == StatusCode.ERROR
                if is_held or not self.__m_keep_unusable_backup(warnings):
                    return self.c_RefuseLoad(warnings)
                return None
            migrated, raw = content.m_was_migrated(), content.m_get_raw_text()
            recovery_msg = (
                StorageConstants.MSG_LOADED_BACKUP_AFTER_CORRUPT
                if damaged
                else StorageConstants.MSG_LOADED_BACKUP_PRIMARY_MISSING
            )
            warnings.append(recovery_msg)
            notice = StorageConstants.MSG_DAMAGED_BACKUP_USED.format(name=damaged)
            return ServiceResult.s_Ok(
                SettingsLoadOutcome(
                    document=content.m_get_document(),
                    origin=StorageOrigin.DISK_BACKUP,
                    migrated=migrated,
                    notice=Config_Join_Notes(
                        notice if damaged else "",
                        self.__m_keep_refused_content(content, warnings),
                    ),
                    warnings=tuple(warnings),
                    notice_after_save=self.__m_keep_before_upgrade(raw, migrated),
                ),
                recovery_msg,
            )
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_READ_ERR}: {exc}", code=StatusCode.ERROR
            )
        finally:
            pass

    def __m_keep_unusable_backup(self, warnings: list[str]) -> bool:
        """Rename a .bak file with unusable content, which the second save would replace.

        False: it could not be renamed, so nothing may be saved.
        """
        try:
            archive = self.__m_backup_archive
            kept = archive.m_move_unusable(archive.m_read_newer_version())
            warnings.append(
                kept.m_get_message()
                or StorageConstants.MSG_BACKUP_KEPT.format(name=kept.m_get_data())
            )
            return kept.m_is_ok()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_RefuseLoad(warnings: list[str]) -> ServiceResult[SettingsLoadOutcome]:
        """Return the error of a load that met a file it could not read."""
        try:
            return ServiceResult.s_Err("; ".join(warnings), code=StatusCode.ERROR)
        except Exception:
            raise
        finally:
            pass

    def __m_load_defaults(
        self, warnings: list[str], notice: str = ""
    ) -> ServiceResult[SettingsLoadOutcome]:
        """Return the factory settings; notice tells the user why."""
        try:
            return ServiceResult.s_Ok(
                SettingsLoadOutcome(
                    document=self.__m_defaults.m_create(),
                    origin=StorageOrigin.FACTORY_DEFAULTS,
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

    def __m_keep_before_upgrade(self, raw_text: str, migrated: bool) -> str:
        """Keep a copy of a file that was upgraded; return the note for the user."""
        try:
            if not migrated:
                return ""
            return Config_Describe_Copy(
                self.__m_archive.m_keep_before_upgrade(raw_text),
                StorageConstants.MSG_UPGRADED,
                StorageConstants.MSG_UPGRADED_NO_COPY,
            )
        except Exception:
            return StorageConstants.MSG_UPGRADED_NO_COPY
        finally:
            pass

    def m_keep_before_repair(self) -> str:
        """Copy the file as last read or written, before refused values are removed from it."""
        try:
            with self.__m_io_lock:
                if self.__m_known_text is None:
                    return ""
                return Config_Describe_Copy(
                    self.__m_archive.m_keep_refused_values(self.__m_known_text),
                    StorageConstants.MSG_REFUSED_KEPT,
                    StorageConstants.MSG_REFUSED_NOT_KEPT,
                )
        except Exception:
            return StorageConstants.MSG_REFUSED_NOT_KEPT
        finally:
            pass

    def __m_keep_refused_content(self, content: SettingsFileContent, warnings: list[str]) -> str:
        """Copy the file before a save when a part of it cannot be used; add the warnings.

        Returns the note for the user, also about a replaced value; empty when only the equalizer
        or its presets are damaged.
        """
        try:
            document, raw_text = content.m_get_document(), content.m_get_raw_text()
            note = ""
            if content.m_get_refused():
                note = Config_Describe_Copy(
                    self.__m_archive.m_keep_damaged_settings(raw_text),
                    StorageConstants.MSG_SETTINGS_KEPT,
                    StorageConstants.MSG_SETTINGS_NOT_KEPT,
                )
                warnings.extend((note, *content.m_get_refused()))
            if document.m_get_eq_presets().m_get_problems():
                warnings.append(
                    Config_Describe_Copy(
                        self.__m_archive.m_keep_damaged_presets(raw_text),
                        StorageConstants.MSG_PRESETS_KEPT,
                        StorageConstants.MSG_PRESETS_NOT_KEPT,
                    )
                )
            if not SettingsFileReader.s_IsEqUsable(document):
                warnings.append(
                    Config_Describe_Copy(
                        self.__m_archive.m_keep_damaged_curve(raw_text),
                        StorageConstants.MSG_CURVE_KEPT,
                        StorageConstants.MSG_CURVE_NOT_KEPT,
                    )
                )
            warnings.extend(content.m_get_notes())
            return Config_Join_Notes(note, *content.m_get_notes())
        except Exception:
            warnings.append(StorageConstants.MSG_SETTINGS_NOT_KEPT)
            return StorageConstants.MSG_SETTINGS_NOT_KEPT
        finally:
            pass

    def __m_load_from_before(
        self, newer: str, warnings: list[str]
    ) -> ServiceResult[SettingsLoadOutcome]:
        """After going back to this version: use its own last file, else the defaults."""
        try:
            for path in (self.__m_backup_path, *self.__m_archive.m_list_copies()):
                if not SettingsFileProbe.s_IsFile(path):
                    continue
                content = SettingsFileReader.s_Read(path).m_get_data()
                if content is None:
                    is_backup = path == self.__m_backup_path
                    if is_backup and not self.__m_keep_unusable_backup(warnings):
                        return self.c_RefuseLoad(warnings)
                    continue
                refused = self.__m_keep_refused_content(content, warnings)
                return ServiceResult.s_Ok(
                    SettingsLoadOutcome(
                        document=content.m_get_document(),
                        origin=StorageOrigin.DISK_BACKUP,
                        migrated=content.m_was_migrated(),
                        warnings=tuple(warnings),
                        notice=Config_Join_Notes(
                            StorageConstants.MSG_NEWER_OLD_USED.format(name=newer), refused
                        ),
                    ),
                    StorageConstants.MSG_NEWER_SET_ASIDE,
                )
            notice = StorageConstants.MSG_NEWER_DEFAULTS_USED.format(name=newer)
            return self.__m_load_defaults(warnings, notice)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_READ_ERR}: {exc}", code=StatusCode.ERROR
            )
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
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_SAVE_FAILED}: {exc}",
                code=StatusCode.ERROR,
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
            message = ""
            # Once per run: two running copies would else leave a file at every save.
            if raw != self.__m_known_text and not self.__m_is_outside_kept:
                copy = self.__m_archive.m_keep_changed_outside(raw)
                self.__m_is_outside_kept = copy.m_is_ok()
                message = Config_Describe_Copy(
                    copy, StorageConstants.MSG_OUTSIDE_KEPT, StorageConstants.MSG_OUTSIDE_NOT_KEPT
                )
            Config_Write_Atomic_Text(self.__m_backup_path, raw)
            return ServiceResult.s_Ok(True, message)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_SAVE_FAILED}: {exc}", code=StatusCode.ERROR
            )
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
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_SAVE_FAILED}: {exc}", code=StatusCode.ERROR
            )
        finally:
            pass
