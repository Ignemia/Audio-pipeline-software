"""Copying the settings folder of the former application name."""

import shutil
from pathlib import Path

import pytest

from src.config import FolderMoveOutcome, SettingsFolderMigrator
from src.config.storage_constants import StorageConstants
from src.dsp_core import StatusCode
from tests.support.folder_migration_constants import FolderMigrationConstants
from tests.support.folder_migration_harness import FolderMigrationHarness

SETTINGS = FolderMigrationConstants.SETTINGS
BACKUP = FolderMigrationConstants.BACKUP
MARKER = FolderMigrationConstants.MARKER
FILES = FolderMigrationConstants.FILES


class TestSettingsFolderMigrator:
    """Copying one settings folder."""

    def test_copies_every_file_and_leaves_the_old_folder(self, tmp_path: Path) -> None:
        """Kept older versions and quarantined files come along; temporary files do not."""
        try:
            old = FolderMigrationHarness.s_WriteFiles(
                tmp_path / "old", {**FILES, "settings.json.tmp": b"half"}
            )
            new = tmp_path / "new"
            result = SettingsFolderMigrator.s_Migrate(old, new)
            assert result.m_get_data() is FolderMoveOutcome.COPIED
            assert FolderMigrationHarness.s_ReadFiles(new) == {**FILES, **MARKER}
            kept = {**FILES, "settings.json.tmp": b"half"}
            assert FolderMigrationHarness.s_ReadFiles(old) == kept
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("present", [SETTINGS, BACKUP])
    def test_never_replaces_settings_of_the_new_name(self, tmp_path: Path, present: str) -> None:
        """A settings file or only its backup is enough to leave the new folder alone."""
        try:
            old = FolderMigrationHarness.s_WriteFiles(tmp_path / "old", FILES)
            new = FolderMigrationHarness.s_WriteFiles(tmp_path / "new", {present: b"mine"})
            moved = SettingsFolderMigrator.s_Migrate(old, new).m_get_data()
            assert moved is FolderMoveOutcome.NOTHING_TO_DO
            assert FolderMigrationHarness.s_ReadFiles(new) == {present: b"mine", **MARKER}
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("copied_before", [True, False])
    def test_deleted_settings_stay_deleted(self, tmp_path: Path, copied_before: bool) -> None:
        """Also for a folder that had its settings before the marker existed."""
        try:
            old = FolderMigrationHarness.s_WriteFiles(tmp_path / "old", FILES)
            new = tmp_path / "new"
            if not copied_before:
                FolderMigrationHarness.s_WriteFiles(new, {SETTINGS: b"mine"})
            assert SettingsFolderMigrator.s_Migrate(old, new).m_is_ok()
            for name in (SETTINGS, BACKUP):
                (new / name).unlink(missing_ok=True)
            moved = SettingsFolderMigrator.s_Migrate(old, new).m_get_data()
            assert moved is FolderMoveOutcome.NOTHING_TO_DO
            assert not SettingsFolderMigrator.c_HasSettings(new)
        except Exception:
            raise
        finally:
            pass

    def test_deleting_the_whole_new_folder_copies_again(self, tmp_path: Path) -> None:
        """The documented way to fetch the old settings once more."""
        try:
            old = FolderMigrationHarness.s_WriteFiles(tmp_path / "old", FILES)
            new = tmp_path / "new"
            moved = SettingsFolderMigrator.s_Migrate(old, new).m_get_data()
            assert moved is FolderMoveOutcome.COPIED
            shutil.rmtree(new)
            moved = SettingsFolderMigrator.s_Migrate(old, new).m_get_data()
            assert moved is FolderMoveOutcome.COPIED
            assert FolderMigrationHarness.s_ReadFiles(new) == {**FILES, **MARKER}
        except Exception:
            raise
        finally:
            pass

    def test_a_folder_that_cannot_be_marked_keeps_its_copy(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The copy counts, the message says what may happen, and the next run marks it."""
        try:
            old = FolderMigrationHarness.s_WriteFiles(tmp_path / "old", FILES)
            new = tmp_path / "new"
            with monkeypatch.context() as patch:
                FolderMigrationHarness.s_FailWritingFile(
                    patch, StorageConstants.FOLDER_COPIED_MARKER, "locked"
                )
                result = SettingsFolderMigrator.s_Migrate(old, new)
                again = SettingsFolderMigrator.s_Migrate(old, new)
            assert result.m_get_data() is FolderMoveOutcome.COPIED_NOT_MARKED
            assert "could not be marked" in result.m_get_message()
            assert result.m_get_code() == StatusCode.WARNING
            assert again.m_is_ok() and "could not be marked" in again.m_get_message()
            assert FolderMigrationHarness.s_ReadFiles(new) == FILES
            assert SettingsFolderMigrator.s_Migrate(old, new).m_get_message() == ""
            assert FolderMigrationHarness.s_ReadFiles(new) == {**FILES, **MARKER}
        except Exception:
            raise
        finally:
            pass

    def test_nothing_to_copy_creates_no_folder(self, tmp_path: Path) -> None:
        """A first installation is not touched."""
        try:
            new = tmp_path / "new"
            result = SettingsFolderMigrator.s_Migrate(tmp_path / "old", new)
            assert result.m_get_data() is FolderMoveOutcome.NOTHING_TO_DO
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
            old = FolderMigrationHarness.s_WriteFiles(tmp_path / "old", FILES)
            new = tmp_path / "new"
            with monkeypatch.context() as patch:
                FolderMigrationHarness.s_FailWritingFile(patch, SETTINGS, "disk full")
                assert SettingsFolderMigrator.s_Migrate(old, new).m_is_err()
            assert not SettingsFolderMigrator.c_HasSettings(new)
            moved = SettingsFolderMigrator.s_Migrate(old, new).m_get_data()
            assert moved is FolderMoveOutcome.COPIED
            assert FolderMigrationHarness.s_ReadFiles(new) == {**FILES, **MARKER}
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
            old = FolderMigrationHarness.s_WriteFiles(tmp_path / "old", FILES)
            new = FolderMigrationHarness.s_WriteFiles(tmp_path / "new", {"keep.txt": b"mine"})
            with monkeypatch.context() as patch:
                FolderMigrationHarness.s_FailNthWrite(patch, failing_write, "disk full")
                assert SettingsFolderMigrator.s_Migrate(old, new).m_is_err()
            assert FolderMigrationHarness.s_ReadFiles(new) == {"keep.txt": b"mine"}
            assert FolderMigrationHarness.s_ReadFiles(old) == FILES
            moved = SettingsFolderMigrator.s_Migrate(old, new).m_get_data()
            assert moved is FolderMoveOutcome.COPIED
            expected = {**FILES, "keep.txt": b"mine", **MARKER}
            assert FolderMigrationHarness.s_ReadFiles(new) == expected
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_removal_is_named_in_the_message(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, logged_failures: list[str]
    ) -> None:
        """The user learns which half-copied files are still there; the log keeps the cause."""
        try:
            old = FolderMigrationHarness.s_WriteFiles(tmp_path / "old", FILES)
            FolderMigrationHarness.s_FailWritingFile(monkeypatch, BACKUP, "locked")
            FolderMigrationHarness.s_RefuseRemove(monkeypatch)
            result = SettingsFolderMigrator.s_Migrate(old, tmp_path / "new")
            assert result.m_is_err()
            assert "could not be removed" in result.m_get_message()
            assert SETTINGS in result.m_get_message()
            assert "locked" not in result.m_get_message()
            assert any("locked" in line for line in logged_failures)
        except Exception:
            raise
        finally:
            pass

    def test_preexisting_non_primary_file_is_not_overwritten_and_staging_is_unique(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Colliding non-primary files in new_dir stay intact and staging uses temp=None."""
        try:
            old = FolderMigrationHarness.s_WriteFiles(tmp_path / "old", FILES)
            local = {"settings.v4.json": b"newer-local"}
            new = FolderMigrationHarness.s_WriteFiles(tmp_path / "new", local)
            with monkeypatch.context() as patch:
                seen_temps = FolderMigrationHarness.s_RecordWriteTemps(patch)
                result = SettingsFolderMigrator.s_Migrate(old, new)
            assert result.m_is_ok() and result.m_get_data() is FolderMoveOutcome.COPIED
            assert seen_temps and all(temp_path is None for temp_path in seen_temps)
            assert FolderMigrationHarness.s_ReadFiles(new) == {**FILES, **local, **MARKER}
        except Exception:
            raise
        finally:
            pass

    def test_symlinks_in_old_dir_are_skipped(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Symlink entries are ignored by SettingsFileProbe/c_FilesInOrder and never copied."""
        try:
            files = {SETTINGS: b'{"a": 1}', "link.json": b"target"}
            old = FolderMigrationHarness.s_WriteFiles(tmp_path / "old", files)
            new = tmp_path / "new"
            with monkeypatch.context() as patch:
                FolderMigrationHarness.s_FakeLstat(
                    patch, old / "link.json", FolderMigrationConstants.SYMLINK_MODE, 6
                )
                result = SettingsFolderMigrator.s_Migrate(old, new)
            assert result.m_is_ok() and result.m_get_data() is FolderMoveOutcome.COPIED
            assert FolderMigrationHarness.s_ReadFiles(new) == {SETTINGS: b'{"a": 1}', **MARKER}
        except Exception:
            raise
        finally:
            pass

    def test_a_linked_settings_file_is_copied_with_its_content(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A settings.json that is a link (kept by a dotfile manager) is not lost."""
        try:
            old = FolderMigrationHarness.s_WriteFiles(tmp_path / "old", {SETTINGS: b'{"a": 1}'})
            new = tmp_path / "new"
            with monkeypatch.context() as patch:
                FolderMigrationHarness.s_FakeLstat(
                    patch, old / SETTINGS, FolderMigrationConstants.SYMLINK_MODE, 6
                )
                result = SettingsFolderMigrator.s_Migrate(old, new)
            assert result.m_is_ok() and result.m_get_data() is FolderMoveOutcome.COPIED
            assert FolderMigrationHarness.s_ReadFiles(new) == {SETTINGS: b'{"a": 1}', **MARKER}
        except Exception:
            raise
        finally:
            pass

    def test_oversized_side_file_is_left_behind_and_named(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A large set-aside file must not keep the settings from moving."""
        try:
            side = "settings.json.corrupt.20260101T000000Z"
            old = FolderMigrationHarness.s_WriteFiles(
                tmp_path / "old", {SETTINGS: b'{"a": 1}', side: b"x"}
            )
            new = tmp_path / "new"
            with monkeypatch.context() as patch:
                FolderMigrationHarness.s_FakeLstat(
                    patch,
                    old / side,
                    FolderMigrationConstants.REGULAR_FILE_MODE,
                    StorageConstants.MAX_SETTINGS_FILE_BYTES + 1,
                )
                result = SettingsFolderMigrator.s_Migrate(old, new)
            assert result.m_get_data() is FolderMoveOutcome.COPIED
            assert side in result.m_get_message()
            assert FolderMigrationHarness.s_ReadFiles(new) == {SETTINGS: b'{"a": 1}', **MARKER}
        except Exception:
            raise
        finally:
            pass

    def test_oversized_file_aborts_without_creating_new_dir(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A settings file over MAX_SETTINGS_FILE_BYTES fails before reading or mkdir."""
        try:
            files = {SETTINGS: b'{"a": 1}'}
            old = FolderMigrationHarness.s_WriteFiles(tmp_path / "old", files)
            new = tmp_path / "new"
            with monkeypatch.context() as patch:
                FolderMigrationHarness.s_FakeLstat(
                    patch,
                    old / SETTINGS,
                    FolderMigrationConstants.REGULAR_FILE_MODE,
                    StorageConstants.MAX_SETTINGS_FILE_BYTES + 1,
                )
                result = SettingsFolderMigrator.s_Migrate(old, new)
            assert result.m_is_err()
            assert result.m_get_data() is FolderMoveOutcome.OLD_FOLDER_STAYS
            assert f"'{SETTINGS}' is larger than" in result.m_get_message()
            assert not new.exists()
        except Exception:
            raise
        finally:
            pass
