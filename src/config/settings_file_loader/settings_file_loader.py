"""Finds the settings to start with: the settings file, its backup, a copy or the defaults."""

from pathlib import Path

from src.config.default_document_source import DefaultDocumentSource
from src.config.enums import StorageOrigin
from src.config.settings_file_content import SettingsFileContent
from src.config.settings_file_loader.utils import Config_Join_Notes
from src.config.settings_file_probe import SettingsFileProbe
from src.config.settings_file_reader import SettingsFileReader
from src.config.settings_load_outcome import SettingsLoadOutcome
from src.config.settings_version_archive import SettingsVersionArchive
from src.config.storage_constants import StorageConstants
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode


class SettingsFileLoader:
    """Loads the first usable file of the chain and keeps every file that a save would lose.

    It renames and copies files but never writes the settings file or its backup.
    """

    def __init__(
        self,
        settings_path: Path,
        backup_path: Path,
        archive: SettingsVersionArchive,
        defaults: DefaultDocumentSource,
    ) -> None:
        """archive keeps the copies; defaults makes the document when no file is usable."""
        try:
            self.__m_path: Path = settings_path
            self.__m_backup_path: Path = backup_path
            self.__m_archive: SettingsVersionArchive = archive
            self.__m_backup_archive: SettingsVersionArchive = SettingsVersionArchive(backup_path)
            self.__m_defaults: DefaultDocumentSource = defaults
            self.__m_primary_text: str | None = None
        except Exception as exc:
            raise ValueError("Failed to initialize SettingsFileLoader") from exc
        finally:
            pass

    def m_get_primary_text(self) -> str | None:
        """Return the text of settings.json when the last load used that file, else None."""
        try:
            return self.__m_primary_text
        except Exception as exc:
            raise RuntimeError("Failed to get the text of the settings file") from exc
        finally:
            pass

    def m_load(self) -> ServiceResult[SettingsLoadOutcome]:
        """Load primary settings.json, quarantining corruption and recovering from .bak.

        A file that cannot be read may be good: it stays as it is, and the load is an error.
        """
        try:
            self.__m_primary_text = None
            warnings: list[str] = []
            damaged = ""
            if SettingsFileProbe.s_IsFile(self.__m_path):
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
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StorageConstants.MSG_READ_ERR
            )
        finally:
            pass

    def __m_load_primary(
        self, warnings: list[str]
    ) -> ServiceResult[SettingsLoadOutcome] | str:
        """Load settings.json, or return the name under which the corrupt file is kept."""
        try:
            parsed = SettingsFileReader.s_Read(self.__m_path)
            content = parsed.m_get_data()
            if parsed.m_is_ok() and content is not None:
                self.__m_primary_text = content.m_get_raw_text()
                return ServiceResult.s_Ok(
                    self.__m_make_outcome(content, StorageOrigin.DISK_PRIMARY, warnings),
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
                kept_as = aside.m_get_data() or self.__m_path.name
                return self.__m_load_from_before(kept_as, warnings)
            quarantined = self.__m_archive.m_quarantine_corrupt()
            warnings.append(
                quarantined.m_get_message()  # it stays, and m_save refuses to replace it
                or f"{StorageConstants.PREFIX_QUARANTINED} '{quarantined.m_get_data()}'"
            )
            return quarantined.m_get_data() or self.__m_path.name
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StorageConstants.MSG_READ_ERR
            )
        finally:
            pass

    def __m_make_outcome(
        self,
        content: SettingsFileContent,
        origin: StorageOrigin,
        warnings: list[str],
        notice: str = "",
    ) -> SettingsLoadOutcome:
        """Return the outcome of a file that could be read, after keeping what a save would lose.

        notice tells the user why this file was used.
        """
        try:
            migrated = content.m_was_migrated()
            refused = self.__m_keep_refused_content(content, warnings)
            return SettingsLoadOutcome(
                document=content.m_get_document(),
                origin=origin,
                migrated=migrated,
                warnings=tuple(warnings),
                notice=Config_Join_Notes(notice, refused),
                notice_after_save=self.__m_keep_before_upgrade(content.m_get_raw_text(), migrated),
            )
        except Exception as exc:
            raise RuntimeError("Failed to describe the loaded settings file") from exc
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
            recovery_msg = (
                StorageConstants.MSG_LOADED_BACKUP_AFTER_CORRUPT
                if damaged
                else StorageConstants.MSG_LOADED_BACKUP_PRIMARY_MISSING
            )
            warnings.append(recovery_msg)
            notice = StorageConstants.MSG_DAMAGED_BACKUP_USED.format(name=damaged)
            return ServiceResult.s_Ok(
                self.__m_make_outcome(
                    content, StorageOrigin.DISK_BACKUP, warnings, notice if damaged else ""
                ),
                recovery_msg,
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StorageConstants.MSG_READ_ERR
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
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StorageConstants.MSG_READ_ERR
            )
        finally:
            pass

    def __m_keep_before_upgrade(self, raw_text: str, migrated: bool) -> str:
        """Keep a copy of a file that was upgraded; return the note for the user."""
        try:
            if not migrated:
                return ""
            return SettingsVersionArchive.s_DescribeCopy(
                self.__m_archive.m_keep_before_upgrade(raw_text),
                StorageConstants.MSG_UPGRADED,
                StorageConstants.MSG_UPGRADED_NO_COPY,
            )
        except Exception:
            return StorageConstants.MSG_UPGRADED_NO_COPY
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
                note = SettingsVersionArchive.s_DescribeCopy(
                    self.__m_archive.m_keep_damaged_settings(raw_text),
                    StorageConstants.MSG_SETTINGS_KEPT,
                    StorageConstants.MSG_SETTINGS_NOT_KEPT,
                )
                warnings.extend((note, *content.m_get_refused()))
            if document.m_get_eq_presets().m_get_problems():
                warnings.append(
                    SettingsVersionArchive.s_DescribeCopy(
                        self.__m_archive.m_keep_damaged_presets(raw_text),
                        StorageConstants.MSG_PRESETS_KEPT,
                        StorageConstants.MSG_PRESETS_NOT_KEPT,
                    )
                )
            if not SettingsFileReader.s_IsEqUsable(document):
                warnings.append(
                    SettingsVersionArchive.s_DescribeCopy(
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
                notice = StorageConstants.MSG_NEWER_OLD_USED.format(name=newer)
                return ServiceResult.s_Ok(
                    self.__m_make_outcome(content, StorageOrigin.DISK_BACKUP, warnings, notice),
                    StorageConstants.MSG_NEWER_SET_ASIDE,
                )
            notice = StorageConstants.MSG_NEWER_DEFAULTS_USED.format(name=newer)
            return self.__m_load_defaults(warnings, notice)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StorageConstants.MSG_READ_ERR
            )
        finally:
            pass
