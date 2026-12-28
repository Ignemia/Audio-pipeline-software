"""Copying the settings folder of the former application name."""

import os
import shutil
from pathlib import Path

import pytest

from src.common import AtomicFileWriter
from src.config import SettingsFolderMigrator, SettingsSchemaConstants
from src.config.storage_constants import StorageConstants
from src.dsp_core import StatusCode

SETTINGS = SettingsSchemaConstants.SETTINGS_FILENAME
BACKUP = f"{SETTINGS}{SettingsSchemaConstants.BACKUP_SUFFIX}"
MARKER = {StorageConstants.FOLDER_COPIED_MARKER: b""}
FILES = {
    SETTINGS: b'{"a": 1}',
    BACKUP: b'{"a": 0}',
    "settings.v4.json": b"old",
    "settings.json.corrupt.20261223T193306Z": b"\xff",
}


def Write_Files(folder: Path, files: dict[str, bytes]) -> Path:
    """Create the folder with these files."""
    try:
        folder.mkdir(parents=True)
        for name, payload in files.items():
            (folder / name).write_bytes(payload)
        return folder
    except Exception:
        raise
    finally:
        pass


def Read_Files(folder: Path) -> dict[str, bytes]:
    """Return every file of the folder."""
    try:
        return {path.name: path.read_bytes() for path in folder.iterdir() if path.is_file()}
    except Exception:
        raise
    finally:
        pass


def Deny_Reading(patch: pytest.MonkeyPatch, denied: Path) -> bool:
    """Make the path and everything below it unreadable, as the operating system would.

    stat raises; os.path.isfile, which Path.is_file uses from Python 3.14 on, answers False.
    """
    try:
        read_stat = Path.stat
        is_file = os.path.isfile

        def Stat(path: Path, *, follow_symlinks: bool = True) -> os.stat_result:
            if path.is_relative_to(denied):
                raise PermissionError(f"Access is denied: {path}")
            return read_stat(path, follow_symlinks=follow_symlinks)

        def Is_File(path: str | Path) -> bool:
            return not Path(path).is_relative_to(denied) and is_file(path)

        patch.setattr(Path, "stat", Stat)
        patch.setattr(os.path, "isfile", Is_File)
        return True
    except Exception:
        raise
    finally:
        pass


class TestSettingsFolderMigrator:
    """Copying one settings folder."""

    def test_copies_every_file_and_leaves_the_old_folder(self, tmp_path: Path) -> None:
        """Kept older versions and quarantined files come along; temporary files do not."""
        try:
            old = Write_Files(tmp_path / "old", {**FILES, "settings.json.tmp": b"half"})
            new = tmp_path / "new"
            result = SettingsFolderMigrator.s_Migrate(old, new)
            assert result.m_get_data() is True
            assert Read_Files(new) == {**FILES, **MARKER}
            assert Read_Files(old) == {**FILES, "settings.json.tmp": b"half"}
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("present", [SETTINGS, BACKUP])
    def test_never_replaces_settings_of_the_new_name(self, tmp_path: Path, present: str) -> None:
        """A settings file or only its backup is enough to leave the new folder alone."""
        try:
            old = Write_Files(tmp_path / "old", FILES)
            new = Write_Files(tmp_path / "new", {present: b"mine"})
            assert SettingsFolderMigrator.s_Migrate(old, new).m_get_data() is False
            assert Read_Files(new) == {present: b"mine", **MARKER}
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("copied_before", [True, False])
    def test_deleted_settings_stay_deleted(self, tmp_path: Path, copied_before: bool) -> None:
        """Also for a folder that had its settings before the marker existed."""
        try:
            old = Write_Files(tmp_path / "old", FILES)
            new = tmp_path / "new"
            if not copied_before:
                Write_Files(new, {SETTINGS: b"mine"})
            assert SettingsFolderMigrator.s_Migrate(old, new).m_is_ok()
            for name in (SETTINGS, BACKUP):
                (new / name).unlink(missing_ok=True)
            assert SettingsFolderMigrator.s_Migrate(old, new).m_get_data() is False
            assert not SettingsFolderMigrator.c_HasSettings(new)
        except Exception:
            raise
        finally:
            pass

    def test_deleting_the_whole_new_folder_copies_again(self, tmp_path: Path) -> None:
        """The documented way to fetch the old settings once more."""
        try:
            old = Write_Files(tmp_path / "old", FILES)
            new = tmp_path / "new"
            assert SettingsFolderMigrator.s_Migrate(old, new).m_get_data() is True
            shutil.rmtree(new)
            assert SettingsFolderMigrator.s_Migrate(old, new).m_get_data() is True
            assert Read_Files(new) == {**FILES, **MARKER}
        except Exception:
            raise
        finally:
            pass

    def test_a_folder_that_cannot_be_marked_keeps_its_copy(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The copy counts, the message says what may happen, and the next run marks it."""
        try:
            old = Write_Files(tmp_path / "old", FILES)
            new = tmp_path / "new"
            write = AtomicFileWriter.s_Write

            def Fail_On_Marker(target: Path, payload: bytes, temp: Path | None = None) -> bool:
                if target.name == StorageConstants.FOLDER_COPIED_MARKER:
                    raise OSError("locked")
                return write(target, payload, temp)

            with monkeypatch.context() as patch:
                patch.setattr(AtomicFileWriter, "s_Write", staticmethod(Fail_On_Marker))
                result = SettingsFolderMigrator.s_Migrate(old, new)
                again = SettingsFolderMigrator.s_Migrate(old, new)
            assert result.m_get_data() is True
            assert "could not be marked" in result.m_get_message()
            assert result.m_get_code() == StatusCode.WARNING
            assert again.m_is_ok() and "could not be marked" in again.m_get_message()
            assert Read_Files(new) == FILES
            assert SettingsFolderMigrator.s_Migrate(old, new).m_get_message() == ""
            assert Read_Files(new) == {**FILES, **MARKER}
        except Exception:
            raise
        finally:
            pass

    def test_nothing_to_copy_creates_no_folder(self, tmp_path: Path) -> None:
        """A first installation is not touched."""
        try:
            new = tmp_path / "new"
            result = SettingsFolderMigrator.s_Migrate(tmp_path / "old", new)
            assert result.m_get_data() is False
            assert not new.exists()
        except Exception:
            raise
        finally:
            pass

    def test_a_copy_that_stopped_halfway_is_repeated(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The settings file is written after the older ones, so a stop leaves the copy due."""
        try:
            old = Write_Files(tmp_path / "old", FILES)
            new = tmp_path / "new"
            write = AtomicFileWriter.s_Write

            def Fail_On_Settings(target: Path, payload: bytes, temp: Path | None = None) -> bool:
                if target.name == SETTINGS:
                    raise OSError("disk full")
                return write(target, payload, temp)

            with monkeypatch.context() as patch:
                patch.setattr(AtomicFileWriter, "s_Write", staticmethod(Fail_On_Settings))
                assert SettingsFolderMigrator.s_Migrate(old, new).m_is_err()
            assert not SettingsFolderMigrator.c_HasSettings(new)
            assert SettingsFolderMigrator.s_Migrate(old, new).m_get_data() is True
            assert Read_Files(new) == {**FILES, **MARKER}
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("failing_write", [1, len(FILES)])
    def test_a_failed_copy_removes_what_this_run_created(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failing_write: int
    ) -> None:
        """A stop at the first or the last file leaves no new file, and the next run copies all."""
        try:
            old = Write_Files(tmp_path / "old", FILES)
            new = Write_Files(tmp_path / "new", {"keep.txt": b"mine"})
            write = AtomicFileWriter.s_Write
            written: list[str] = []

            def Fail_Once(target: Path, payload: bytes, temp: Path | None = None) -> bool:
                written.append(target.name)
                if len(written) == failing_write:
                    raise OSError("disk full")
                return write(target, payload, temp)

            with monkeypatch.context() as patch:
                patch.setattr(AtomicFileWriter, "s_Write", staticmethod(Fail_Once))
                assert SettingsFolderMigrator.s_Migrate(old, new).m_is_err()
            assert Read_Files(new) == {"keep.txt": b"mine"}
            assert Read_Files(old) == FILES
            assert SettingsFolderMigrator.s_Migrate(old, new).m_get_data() is True
            assert Read_Files(new) == {**FILES, "keep.txt": b"mine", **MARKER}
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_removal_is_named_in_the_message(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The user learns which half-copied files are still in the new folder."""
        try:
            old = Write_Files(tmp_path / "old", FILES)
            write = AtomicFileWriter.s_Write

            def Fail_On_Backup(target: Path, payload: bytes, temp: Path | None = None) -> bool:
                if target.name == BACKUP:
                    raise OSError("locked")
                return write(target, payload, temp)

            monkeypatch.setattr(AtomicFileWriter, "s_Write", staticmethod(Fail_On_Backup))
            monkeypatch.setattr(AtomicFileWriter, "s_Remove", staticmethod(lambda _path: False))
            result = SettingsFolderMigrator.s_Migrate(old, tmp_path / "new")
            assert result.m_is_err()
            assert "could not be removed" in result.m_get_message()
            assert SETTINGS in result.m_get_message()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("unreadable", ["", SETTINGS, "settings.v4.json"])
    def test_what_cannot_be_read_is_an_error_and_is_copied_later(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, unreadable: str
    ) -> None:
        """The whole old folder or one file of it: no defaults take the place of the settings."""
        try:
            old = Write_Files(tmp_path / "old", FILES)
            new = tmp_path / "new"
            with monkeypatch.context() as patch:
                Deny_Reading(patch, old / unreadable)
                result = SettingsFolderMigrator.s_Migrate(old, new)
            assert result.m_is_err()
            assert "keeps using" in result.m_get_message()
            assert not new.exists() or not Read_Files(new)
            assert SettingsFolderMigrator.s_Migrate(old, new).m_get_data() is True
            assert Read_Files(new) == {**FILES, **MARKER}
        except Exception:
            raise
        finally:
            pass

    def test_an_unreadable_new_folder_is_not_overwritten(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Settings that are there but cannot be read do not count as missing."""
        try:
            old = Write_Files(tmp_path / "old", FILES)
            new = Write_Files(tmp_path / "new", {SETTINGS: b"mine"})
            with monkeypatch.context() as patch:
                Deny_Reading(patch, new)
                assert SettingsFolderMigrator.s_Migrate(old, new).m_is_err()
            assert Read_Files(new) == {SETTINGS: b"mine"}
        except Exception:
            raise
        finally:
            pass

    def test_an_unreadable_old_folder_does_not_replace_own_settings(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """With settings of its own the new folder stays in use, and nothing is marked yet."""
        try:
            old = Write_Files(tmp_path / "old", FILES)
            new = Write_Files(tmp_path / "new", {SETTINGS: b"mine"})
            with monkeypatch.context() as patch:
                Deny_Reading(patch, old)
                result = SettingsFolderMigrator.s_Migrate(old, new)
            assert result.m_is_ok() and result.m_get_data() is False
            assert Read_Files(new) == {SETTINGS: b"mine"}
        except Exception:
            raise
        finally:
            pass
