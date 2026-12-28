"""Copies the settings saved under the former application name to the current folder."""

import stat
from pathlib import Path

from src.common import AtomicFileWriter
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.storage_constants import StorageConstants
from src.dsp_core import ServiceResult, StatusCode


class SettingsFolderMigrator:
    """The old folder is only read, so an older version of the app keeps working with it."""

    @staticmethod
    def s_Migrate(old_dir: Path, new_dir: Path) -> ServiceResult[bool]:
        """Copy every settings file once; OK with True when copied, with False when nothing was due.

        A marker in the new folder notes that it has happened, so deleted settings stay deleted.
        Deleting the whole new folder copies again.

        The backup comes last: a stop halfway leaves no settings file and is repeated next time,
        or leaves the complete settings file without its backup. A failed copy removes the files
        this run created, so the next start tries again. A folder or file that cannot be read is a
        failed copy, except an unreadable old folder when the new one has settings of its own.
        """
        created: list[Path] = []
        try:
            if SettingsFolderMigrator.c_IsFile(new_dir / StorageConstants.FOLDER_COPIED_MARKER):
                return ServiceResult.s_Ok(False)
            has_own = SettingsFolderMigrator.c_HasSettings(new_dir)
            try:
                has_old = SettingsFolderMigrator.c_HasSettings(old_dir)
            except OSError:
                if not has_own:
                    raise
                has_old = False  # nothing would be copied; the next start looks again
            if not has_old:
                return ServiceResult.s_Ok(False)
            if has_own:
                marked = SettingsFolderMigrator.c_Mark(new_dir)
                if marked.m_is_err():
                    return SettingsFolderMigrator.c_Warn(False, marked.m_get_message())
                return ServiceResult.s_Ok(False)
            new_dir.mkdir(parents=True, exist_ok=True)
            for source in SettingsFolderMigrator.c_FilesInOrder(old_dir):
                target = new_dir / source.name
                temp = Path(f"{target}{SettingsSchemaConstants.TEMP_SUFFIX}")
                is_new = not target.exists()
                AtomicFileWriter.s_Write(target, source.read_bytes(), temp)
                if is_new:
                    created.append(target)
            message = StorageConstants.MSG_FOLDER_COPIED.format(old=old_dir, new=new_dir)
            marked = SettingsFolderMigrator.c_Mark(new_dir)
            if marked.m_is_err():
                return SettingsFolderMigrator.c_Warn(True, f"{message}. {marked.m_get_message()}")
            return ServiceResult.s_Ok(True, message)
        except Exception as exc:
            message = f"{StorageConstants.MSG_FOLDER_COPY_FAILED.format(old=old_dir)}: {exc}"
            left = SettingsFolderMigrator.c_Remove(created)
            if left:
                message += ". " + StorageConstants.MSG_FOLDER_CLEANUP_FAILED.format(
                    files=", ".join(left), new=new_dir
                )
            return ServiceResult.s_Err(message, code=StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_HasSettings(folder: Path) -> bool:
        """Return True when the folder holds a settings file or its backup.

        Raises OSError when that cannot be found out.
        """
        try:
            name = SettingsSchemaConstants.SETTINGS_FILENAME
            backup = f"{name}{SettingsSchemaConstants.BACKUP_SUFFIX}"
            return SettingsFolderMigrator.c_IsFile(
                folder / name
            ) or SettingsFolderMigrator.c_IsFile(folder / backup)
        except OSError:
            raise
        finally:
            pass

    @staticmethod
    def c_IsFile(path: Path) -> bool:
        """Return True for a file, False when there is none; raise OSError when it is unreadable.

        Path.is_file is not used: from Python 3.14 on it answers False for an unreadable path.
        """
        try:
            return stat.S_ISREG(path.stat().st_mode)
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
            temp = Path(f"{marker}{SettingsSchemaConstants.TEMP_SUFFIX}")
            AtomicFileWriter.s_Write(marker, b"", temp)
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
            name = SettingsSchemaConstants.SETTINGS_FILENAME
            last = (name, f"{name}{SettingsSchemaConstants.BACKUP_SUFFIX}")
            files = [
                path
                for path in folder.iterdir()
                if path.suffix != SettingsSchemaConstants.TEMP_SUFFIX
                and SettingsFolderMigrator.c_IsFile(path)
            ]
            return sorted(
                files, key=lambda path: last.index(path.name) if path.name in last else -1
            )
        except Exception as exc:
            raise RuntimeError(f"Failed to list {folder}") from exc
        finally:
            pass
