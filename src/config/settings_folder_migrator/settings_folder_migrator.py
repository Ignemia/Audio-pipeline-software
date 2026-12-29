"""Copies the settings an earlier version saved elsewhere to the current folder."""

import stat
from pathlib import Path

from src.common import AtomicFileWriter
from src.config.settings_folder_migrator.enums import (
    FolderMoveOutcome,
    FolderMovePlan,
)
from src.config.storage_constants import StorageConstants
from src.dsp_core import ServiceResult, StatusCode


class SettingsFolderMigrator:
    """The old folder is only read, so an older version of the app keeps working with it."""

    @staticmethod
    def s_ChooseSource(former_dirs: tuple[Path, ...]) -> Path:
        """Return the newest folder an earlier version has used; the oldest when none was.

        A folder with the marker but no settings had them deleted, so no older folder brings them
        back. A folder that cannot be read is chosen too, so that s_Migrate reports it.
        """
        try:
            for folder in former_dirs:
                try:
                    marked = SettingsFolderMigrator.c_IsFile(
                        folder / StorageConstants.FOLDER_COPIED_MARKER
                    )
                    if marked or SettingsFolderMigrator.c_HasSettings(folder):
                        return folder
                except OSError:
                    return folder
            return former_dirs[-1]
        except Exception as exc:
            raise RuntimeError("Failed to choose the folder to copy from") from exc
        finally:
            pass

    @staticmethod
    def s_Migrate(old_dir: Path, new_dir: Path) -> ServiceResult[FolderMoveOutcome]:
        """Copy every settings file once; the data says what happened, an error why it failed.

        A marker in the new folder notes that it has happened, so deleted settings stay deleted.
        Deleting the whole new folder copies again.
        """
        try:
            planned = SettingsFolderMigrator.c_Plan(old_dir, new_dir)
            plan = planned.m_get_data()
            if plan is FolderMovePlan.COPY:
                return SettingsFolderMigrator.c_Copy(old_dir, new_dir)
            if plan is FolderMovePlan.MARK_ONLY:
                marked = SettingsFolderMigrator.c_Mark(new_dir)
                if marked.m_is_err():
                    return SettingsFolderMigrator.c_Warn(
                        FolderMoveOutcome.NOT_MARKED, marked.m_get_message()
                    )
            if plan is FolderMovePlan.OLD_UNREADABLE:
                return SettingsFolderMigrator.c_Failed(
                    FolderMoveOutcome.OLD_FOLDER_STAYS,
                    StorageConstants.MSG_FOLDER_COPY_FAILED.format(old=old_dir),
                    planned.m_get_message(),
                )
            if plan is FolderMovePlan.NEW_UNREADABLE:
                return SettingsFolderMigrator.c_Failed(
                    FolderMoveOutcome.NEW_FOLDER_UNREADABLE,
                    StorageConstants.MSG_FOLDER_CHECK_FAILED.format(new=new_dir),
                    planned.m_get_message(),
                )
            return ServiceResult.s_Ok(FolderMoveOutcome.NOTHING_TO_DO)
        except Exception as exc:
            return SettingsFolderMigrator.c_Failed(
                FolderMoveOutcome.NEW_FOLDER_UNREADABLE,
                StorageConstants.MSG_FOLDER_CHECK_FAILED.format(new=new_dir),
                str(exc),
            )
        finally:
            pass

    @staticmethod
    def c_Plan(old_dir: Path, new_dir: Path) -> ServiceResult[FolderMovePlan]:
        """Decide what to do; for an unreadable folder the message says what went wrong."""
        try:
            try:
                if SettingsFolderMigrator.c_IsFile(
                    new_dir / StorageConstants.FOLDER_COPIED_MARKER
                ):
                    return ServiceResult.s_Ok(FolderMovePlan.NOTHING)
                has_own = SettingsFolderMigrator.c_HasSettings(new_dir)
            except OSError as exc:
                # Old settings that exist are worth more than a new folder nobody can read.
                if SettingsFolderMigrator.c_OldHasSettings(old_dir):
                    return ServiceResult.s_Ok(FolderMovePlan.OLD_UNREADABLE, str(exc))
                return ServiceResult.s_Ok(FolderMovePlan.NEW_UNREADABLE, str(exc))
            try:
                has_old = SettingsFolderMigrator.c_HasSettings(old_dir)
            except OSError as exc:
                if not has_own:
                    return ServiceResult.s_Ok(FolderMovePlan.OLD_UNREADABLE, str(exc))
                has_old = False  # nothing would be copied; the next start looks again
            if not has_old:
                return ServiceResult.s_Ok(FolderMovePlan.NOTHING)
            return ServiceResult.s_Ok(
                FolderMovePlan.MARK_ONLY if has_own else FolderMovePlan.COPY
            )
        except Exception as exc:
            return ServiceResult.s_Ok(FolderMovePlan.NEW_UNREADABLE, str(exc))
        finally:
            pass

    @staticmethod
    def c_Copy(old_dir: Path, new_dir: Path) -> ServiceResult[FolderMoveOutcome]:
        """Copy the files of the old folder into the new one and mark it.

        The backup comes last: a stop halfway leaves no settings file and is repeated next time,
        or leaves the complete settings file without its backup. A failed copy removes the files
        this run created, so the next start tries again. Pre-existing non-primary files in the new
        folder are left untouched.
        """
        created: list[Path] = []
        try:
            primary_names = (
                StorageConstants.SETTINGS_FILENAME,
                StorageConstants.BACKUP_FILENAME,
            )
            sources: list[Path] = []
            too_large: list[str] = []
            for source in SettingsFolderMigrator.c_FilesInOrder(old_dir):
                info = source.lstat()
                if stat.S_ISLNK(info.st_mode):
                    info = source.stat()  # a linked settings file: what it points to is copied
                if info.st_size <= StorageConstants.MAX_SETTINGS_FILE_BYTES:
                    sources.append(source)
                elif source.name in primary_names:
                    raise ValueError(
                        StorageConstants.MSG_FOLDER_FILE_TOO_LARGE.format(name=source.name)
                    )
                else:  # a side file the app does not load, such as a set-aside large file
                    too_large.append(source.name)
            new_dir.mkdir(parents=True, exist_ok=True)
            for source in sources:
                target = new_dir / source.name
                if SettingsFolderMigrator.c_PathExists(target):
                    if source.name in primary_names:
                        raise FileExistsError(
                            StorageConstants.MSG_FOLDER_ENTRY_EXISTS.format(target=target)
                        )
                    continue
                AtomicFileWriter.s_Write(target, source.read_bytes(), None)
                created.append(target)
            message = StorageConstants.MSG_FOLDER_COPIED.format(old=old_dir, new=new_dir)
            if too_large:
                left_behind = StorageConstants.MSG_FOLDER_LEFT_BEHIND.format(
                    files=", ".join(too_large)
                )
                message = f"{message}. {left_behind}"
            marked = SettingsFolderMigrator.c_Mark(new_dir)
            if marked.m_is_err():
                return SettingsFolderMigrator.c_Warn(
                    FolderMoveOutcome.COPIED_NOT_MARKED, f"{message}. {marked.m_get_message()}"
                )
            return ServiceResult.s_Ok(FolderMoveOutcome.COPIED, message)
        except Exception as exc:
            reason = str(exc)
            left = SettingsFolderMigrator.c_Remove(created)
            if left:
                reason += ". " + StorageConstants.MSG_FOLDER_CLEANUP_FAILED.format(
                    files=", ".join(left), new=new_dir
                )
            return SettingsFolderMigrator.c_Failed(
                FolderMoveOutcome.OLD_FOLDER_STAYS,
                StorageConstants.MSG_FOLDER_COPY_FAILED.format(old=old_dir),
                reason,
            )
        finally:
            pass

    @staticmethod
    def c_Failed(
        outcome: FolderMoveOutcome, what: str, reason: str
    ) -> ServiceResult[FolderMoveOutcome]:
        """Return the error result of a move that did not work."""
        try:
            return ServiceResult.s_Err(f"{what}: {reason}", code=StatusCode.ERROR, data=outcome)
        except Exception as exc:
            raise RuntimeError("Failed to build the error result") from exc
        finally:
            pass

    @staticmethod
    def c_OldHasSettings(folder: Path) -> bool:
        """Return True when folder holds readable old settings; False when absent or unreadable."""
        try:
            return SettingsFolderMigrator.c_HasSettings(folder)
        except OSError:
            return False
        finally:
            pass

    @staticmethod
    def c_HasSettings(folder: Path) -> bool:
        """Return True when the folder holds a settings file or its backup.

        Raises OSError when that cannot be found out.
        """
        try:
            name = StorageConstants.SETTINGS_FILENAME
            backup = StorageConstants.BACKUP_FILENAME
            return SettingsFolderMigrator.c_IsSettingsFile(
                folder / name
            ) or SettingsFolderMigrator.c_IsSettingsFile(folder / backup)
        except OSError:
            raise
        finally:
            pass

    @staticmethod
    def c_PathExists(path: Path) -> bool:
        """Return True when a directory entry exists at path; raise OSError when unreadable."""
        try:
            path.lstat()
            return True
        except (FileNotFoundError, NotADirectoryError):
            return False
        finally:
            pass

    @staticmethod
    def c_IsFile(path: Path) -> bool:
        """Return True for a regular non-symlink file; raise OSError if unreadable.

        Uses lstat so symlinks are never followed and Python 3.14+ Path.is_file masking is avoided.
        """
        try:
            return stat.S_ISREG(path.lstat().st_mode)
        except (FileNotFoundError, NotADirectoryError):
            return False
        finally:
            pass

    @staticmethod
    def c_IsSettingsFile(path: Path) -> bool:
        """Return True for a regular file or a link to one; raise OSError if unreadable.

        For settings.json and its backup only: the app reads them through a link too.
        """
        try:
            mode = path.lstat().st_mode
            if stat.S_ISLNK(mode):
                mode = path.stat().st_mode
            return stat.S_ISREG(mode)
        except (FileNotFoundError, NotADirectoryError):
            return False
        finally:
            pass

    @staticmethod
    def c_Mark(new_dir: Path) -> ServiceResult[bool]:
        """Note in the folder that the copy has happened; the error says why it could not be noted.

        A failure does not undo the copy: the next start finds the settings and tries again.
        """
        try:
            marker = new_dir / StorageConstants.FOLDER_COPIED_MARKER
            AtomicFileWriter.s_Write(marker, b"", None)
            return ServiceResult.s_Ok(True)
        except OSError as exc:
            message = StorageConstants.MSG_FOLDER_MARK_FAILED.format(new=new_dir)
            return ServiceResult.s_Err(f"{message}: {exc}")
        finally:
            pass

    @staticmethod
    def c_Warn(
        outcome: FolderMoveOutcome, message: str
    ) -> ServiceResult[FolderMoveOutcome]:
        """Return a success that the caller has to log as a warning."""
        try:
            return ServiceResult(
                success=True, code=StatusCode.WARNING, message=message, data=outcome
            )
        except Exception as exc:
            raise RuntimeError("Failed to build the warning result") from exc
        finally:
            pass

    @staticmethod
    def c_Remove(files: list[Path]) -> list[str]:
        """Delete the files, the last written first; return the names that are still there."""
        try:
            return [path.name for path in reversed(files) if not AtomicFileWriter.s_Remove(path)]
        except Exception:
            return [path.name for path in files]
        finally:
            pass

    @staticmethod
    def c_FilesInOrder(folder: Path) -> list[Path]:
        """List the kept older files first, then the settings file, then its backup."""
        try:
            name = StorageConstants.SETTINGS_FILENAME
            last = (name, StorageConstants.BACKUP_FILENAME)
            files = [
                path
                for path in folder.iterdir()
                if path.suffix != StorageConstants.TEMP_SUFFIX
                # s_Migrate writes its own marker last; a copied one would end a halted copy
                and path.name != StorageConstants.FOLDER_COPIED_MARKER
                and not path.name.startswith(AtomicFileWriter.TEMP_PREFIX)
                and (
                    SettingsFolderMigrator.c_IsSettingsFile(path)
                    if path.name in last
                    else SettingsFolderMigrator.c_IsFile(path)
                )
            ]
            return sorted(
                files, key=lambda path: last.index(path.name) if path.name in last else -1
            )
        except Exception as exc:
            raise RuntimeError(f"Failed to list {folder}") from exc
        finally:
            pass
