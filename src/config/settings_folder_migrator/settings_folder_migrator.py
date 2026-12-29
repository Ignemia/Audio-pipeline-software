"""Copies the settings an earlier version saved elsewhere to the current folder."""

import stat
from pathlib import Path

from src.common import AtomicFileWriter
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
    def s_Migrate(old_dir: Path, new_dir: Path) -> ServiceResult[bool]:
        """Copy every settings file once; OK with True when copied, with False when nothing was due.

        A marker in the new folder notes that it has happened, so deleted settings stay deleted.
        Deleting the whole new folder copies again.

        The backup comes last: a stop halfway leaves no settings file and is repeated next time,
        or leaves the complete settings file without its backup. A failed copy removes the files
        this run created, so the next start tries again. Pre-existing non-primary files in the new
        folder are left untouched. On error, data is True when the caller should keep using
        old_dir to preserve existing or unreadable old settings, and False when old_dir has none.
        """
        created: list[Path] = []
        preserve_old = False
        try:
            try:
                if SettingsFolderMigrator.c_IsFile(
                    new_dir / StorageConstants.FOLDER_COPIED_MARKER
                ):
                    return ServiceResult.s_Ok(False)
                has_own = SettingsFolderMigrator.c_HasSettings(new_dir)
            except OSError:
                preserve_old = SettingsFolderMigrator.c_OldHasSettings(old_dir)
                raise
            try:
                has_old = SettingsFolderMigrator.c_HasSettings(old_dir)
            except OSError:
                if not has_own:
                    preserve_old = True
                    raise
                has_old = False  # nothing would be copied; the next start looks again
            if not has_old:
                return ServiceResult.s_Ok(False)
            if has_own:
                marked = SettingsFolderMigrator.c_Mark(new_dir)
                if marked.m_is_err():
                    return SettingsFolderMigrator.c_Warn(False, marked.m_get_message())
                return ServiceResult.s_Ok(False)
            preserve_old = True
            sources = SettingsFolderMigrator.c_FilesInOrder(old_dir)
            for source in sources:
                info = source.lstat()
                if stat.S_ISLNK(info.st_mode):
                    info = source.stat()  # a linked settings file: what it points to is copied
                if info.st_size > StorageConstants.MAX_SETTINGS_FILE_BYTES:
                    raise ValueError(
                        StorageConstants.MSG_FOLDER_FILE_TOO_LARGE.format(name=source.name)
                    )
            new_dir.mkdir(parents=True, exist_ok=True)
            primary_names = (
                StorageConstants.SETTINGS_FILENAME,
                StorageConstants.BACKUP_FILENAME,
            )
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
            marked = SettingsFolderMigrator.c_Mark(new_dir)
            if marked.m_is_err():
                return SettingsFolderMigrator.c_Warn(True, f"{message}. {marked.m_get_message()}")
            return ServiceResult.s_Ok(True, message)
        except Exception as exc:
            if preserve_old:
                message = f"{StorageConstants.MSG_FOLDER_COPY_FAILED.format(old=old_dir)}: {exc}"
            else:
                message = f"{StorageConstants.MSG_FOLDER_CHECK_FAILED.format(new=new_dir)}: {exc}"
            left = SettingsFolderMigrator.c_Remove(created)
            if left:
                message += ". " + StorageConstants.MSG_FOLDER_CLEANUP_FAILED.format(
                    files=", ".join(left), new=new_dir
                )
            return ServiceResult.s_Err(message, code=StatusCode.ERROR, data=preserve_old)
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
    def c_Warn(copied: bool, message: str) -> ServiceResult[bool]:
        """Return a success that the caller has to log as a warning."""
        try:
            return ServiceResult(
                success=True, code=StatusCode.WARNING, message=message, data=copied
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
