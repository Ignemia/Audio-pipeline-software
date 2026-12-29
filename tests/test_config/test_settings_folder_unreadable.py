"""Copying the settings folder when a folder or a file cannot be read."""

from pathlib import Path

import pytest

from src.config import FolderMoveOutcome, SettingsFolderMigrator
from src.diagnostics import RuntimeLog
from tests.support.folder_migration_constants import FolderMigrationConstants
from tests.support.folder_migration_harness import FolderMigrationHarness

SETTINGS = FolderMigrationConstants.SETTINGS
MARKER = FolderMigrationConstants.MARKER
FILES = FolderMigrationConstants.FILES


class TestSettingsFolderMigratorUnreadable:
    """What cannot be read is neither replaced nor taken for missing."""

    @pytest.mark.parametrize("unreadable", ["", SETTINGS, "settings.v4.json"])
    def test_what_cannot_be_read_is_an_error_and_is_copied_later(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, unreadable: str
    ) -> None:
        """The whole old folder or one file of it: no defaults take the place of the settings."""
        try:
            old = FolderMigrationHarness.s_WriteFiles(tmp_path / "old", FILES)
            new = tmp_path / "new"
            with monkeypatch.context() as patch:
                FolderMigrationHarness.s_DenyReading(patch, old / unreadable)
                result = SettingsFolderMigrator.s_Migrate(old, new)
            assert result.m_is_err()
            assert "keeps using" in result.m_get_message()
            assert not new.exists() or not FolderMigrationHarness.s_ReadFiles(new)
            moved = SettingsFolderMigrator.s_Migrate(old, new).m_get_data()
            assert moved is FolderMoveOutcome.COPIED
            assert FolderMigrationHarness.s_ReadFiles(new) == {**FILES, **MARKER}
        except Exception:
            raise
        finally:
            pass

    def test_an_unreadable_new_folder_is_not_overwritten(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Settings that are there but cannot be read do not count as missing."""
        try:
            old = FolderMigrationHarness.s_WriteFiles(tmp_path / "old", FILES)
            new = FolderMigrationHarness.s_WriteFiles(tmp_path / "new", {SETTINGS: b"mine"})
            with monkeypatch.context() as patch:
                FolderMigrationHarness.s_DenyReading(patch, new)
                assert SettingsFolderMigrator.s_Migrate(old, new).m_is_err()
            assert FolderMigrationHarness.s_ReadFiles(new) == {SETTINGS: b"mine"}
        except Exception:
            raise
        finally:
            pass

    def test_an_unreadable_old_folder_does_not_replace_own_settings(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """With settings of its own the new folder stays in use, and nothing is marked yet."""
        try:
            old = FolderMigrationHarness.s_WriteFiles(tmp_path / "old", FILES)
            new = FolderMigrationHarness.s_WriteFiles(tmp_path / "new", {SETTINGS: b"mine"})
            with monkeypatch.context() as patch:
                FolderMigrationHarness.s_DenyReading(patch, old)
                result = SettingsFolderMigrator.s_Migrate(old, new)
            assert result.m_is_ok() and result.m_get_data() is FolderMoveOutcome.NOTHING_TO_DO
            assert FolderMigrationHarness.s_ReadFiles(new) == {SETTINGS: b"mine"}
        except Exception:
            raise
        finally:
            pass

    def test_unreadable_new_folder_without_old_settings_does_not_request_fallback(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """When old_dir has no settings, an unreadable new_dir gives NEW_FOLDER_UNREADABLE."""
        try:
            old = tmp_path / "old"
            new = FolderMigrationHarness.s_WriteFiles(tmp_path / "new", {SETTINGS: b"mine"})
            with monkeypatch.context() as patch:
                FolderMigrationHarness.s_DenyReading(patch, new)
                result = SettingsFolderMigrator.s_Migrate(old, new)
            assert result.m_is_err()
            assert result.m_get_data() is FolderMoveOutcome.NEW_FOLDER_UNREADABLE
            assert "keeps using" not in result.m_get_message()
        except Exception:
            raise
        finally:
            pass

    def test_lstat_permission_error_on_target_aborts_and_rolls_back(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An unreadable target path during copy raises via lstat instead of returning False."""
        try:
            old = FolderMigrationHarness.s_WriteFiles(tmp_path / "old", FILES)
            new = tmp_path / "new"
            with monkeypatch.context() as patch:
                FolderMigrationHarness.s_DenyPathCall(patch, "lstat", new / SETTINGS)
                result = SettingsFolderMigrator.s_Migrate(old, new)
            assert result.m_is_err()
            assert result.m_get_data() is FolderMoveOutcome.OLD_FOLDER_STAYS
            assert FolderMigrationHarness.s_ReadFiles(new) == {}
        except Exception:
            raise
        finally:
            pass

    def test_unreadable_old_dir_listing_does_not_create_empty_new_dir(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """If listing old_dir fails, new_dir is not created before the error is returned."""
        try:
            old = FolderMigrationHarness.s_WriteFiles(tmp_path / "old", FILES)
            new = tmp_path / "new"
            with monkeypatch.context() as patch:
                FolderMigrationHarness.s_DenyPathCall(patch, "iterdir", old)
                result = SettingsFolderMigrator.s_Migrate(old, new)
            assert result.m_is_err()
            assert result.m_get_data() is FolderMoveOutcome.OLD_FOLDER_STAYS
            assert not new.exists()
        except Exception:
            raise
        finally:
            pass

    def test_an_unexpected_failure_is_logged_with_its_type_and_place(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The log gets the exception itself; the user reads only which folder was not checked."""
        logged: list[object] = []

        def note(*entry: object) -> bool:
            """Keep the exception of the log entry."""
            try:
                logged.append(entry[4])
                return True
            except Exception:
                raise
            finally:
                pass

        def fail(_old: Path, _new: Path) -> bool:
            """Stand in for a bug in the check of the folders."""
            try:
                raise KeyError("boom")
            except Exception:
                raise
            finally:
                pass

        try:
            monkeypatch.setattr(RuntimeLog, "s_Write", note)
            monkeypatch.setattr(SettingsFolderMigrator, "c_Plan", fail)
            result = SettingsFolderMigrator.s_Migrate(tmp_path / "old", tmp_path / "new")
            assert result.m_get_data() is FolderMoveOutcome.NEW_FOLDER_UNREADABLE
            assert "could not be checked" in result.m_get_message()
            assert "boom" not in result.m_get_message()
            [failure] = logged
            assert isinstance(failure, KeyError) and failure.__traceback__ is not None
        except Exception:
            raise
        finally:
            pass
