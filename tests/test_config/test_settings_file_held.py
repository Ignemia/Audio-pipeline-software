"""A settings file that another program holds is neither replaced nor called damaged."""

import json
import os
from pathlib import Path
from unittest.mock import Mock

import pytest

from src.config import (
    DefaultSettingsFactory,
    LocalJsonSettingsRepository,
    PipelineStateStoreService,
    SettingsDocumentEditor,
    SettingsSaving,
    SettingsSchemaConstants,
    StorageOrigin,
)
from src.config.global_settings_model import GlobalSettingsModel
from src.config.settings_upgrade_v4 import SettingsUpgradeV4
from src.config.state_store_constants import StateStoreConstants
from src.dsp_core import NodeIds

CURRENT = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION


class TestSettingsFileHeld:
    """A virus scanner, a backup or a sync tool has the file open while the app wants it."""

    @staticmethod
    def c_Write(path: Path, buffer_size: int, version: int = CURRENT) -> str:
        """Write a small settings file and return its text."""
        try:
            text = json.dumps({"schema_version": version, "global": {"buffer_size": buffer_size}})
            path.write_text(text, encoding="utf-8")
            return text
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Hold(monkeypatch: pytest.MonkeyPatch, path: Path, reads: int) -> list[Path]:
        """Refuse that many reads of path; return the list that takes the refused ones."""
        try:
            real_read = Path.read_text
            refused: list[Path] = []

            def Refuse_Read(
                wanted: Path, encoding: str | None = None, errors: str | None = None
            ) -> str:
                """Fail for the held file; its size can still be read, as with a real lock."""
                if wanted == path and len(refused) < reads:
                    refused.append(wanted)
                    raise PermissionError("held by a scanner")
                return real_read(wanted, encoding=encoding, errors=errors)

            monkeypatch.setattr(Path, "read_text", Refuse_Read)
            return refused
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Files(folder: Path) -> dict[str, str]:
        """Return the name and the content of every file."""
        try:
            return {item.name: item.read_bytes().decode("utf-8") for item in folder.iterdir()}
        except Exception:
            raise
        finally:
            pass

    def test_a_file_held_for_a_moment_is_read_again(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The user's settings are used, not the older ones of the backup."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            self.c_Write(repo.m_get_settings_path(), 256)
            self.c_Write(repo.m_get_backup_path(), 512)
            refused = self.c_Hold(monkeypatch, repo.m_get_settings_path(), reads=1)
            loaded = repo.m_load().m_get_data()
            assert len(refused) == 1
            assert loaded is not None
            assert loaded.m_get_origin() == StorageOrigin.DISK_PRIMARY
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("version", [CURRENT, CURRENT + 1])
    def test_a_held_file_stays_and_nothing_is_saved_over_it(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, version: int
    ) -> None:
        """No rename, no backup and no defaults instead; a save fails, too."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            self.c_Write(repo.m_get_settings_path(), 256, version)
            self.c_Write(repo.m_get_backup_path(), 512)
            before = self.c_Files(tmp_path)
            self.c_Hold(monkeypatch, repo.m_get_settings_path(), reads=99)
            assert repo.m_load().m_is_err()
            assert repo.m_save(DefaultSettingsFactory.s_CreateDefaultDocument()).m_is_err()
            assert self.c_Files(tmp_path) == before
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("primary", ["missing", "damaged", "newer"])
    def test_a_held_backup_that_is_needed_stays(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, primary: str
    ) -> None:
        """The defaults would replace it at the second save; the next start can read it."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            if primary == "damaged":
                repo.m_get_settings_path().write_text("{,", encoding="utf-8")
            if primary == "newer":
                self.c_Write(repo.m_get_settings_path(), 64, CURRENT + 1)
            self.c_Write(repo.m_get_backup_path(), 512)
            before = self.c_Files(tmp_path)
            with monkeypatch.context() as held:
                self.c_Hold(held, repo.m_get_backup_path(), reads=99)
                assert repo.m_load().m_is_err()
            assert self.c_Files(tmp_path) == before
            loaded = repo.m_load().m_get_data()
            assert loaded is not None
            assert loaded.m_get_origin() == StorageOrigin.DISK_BACKUP
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("version", [CURRENT, 4])
    @pytest.mark.parametrize("failure", [MemoryError("no room"), KeyError("own mistake")])
    def test_a_failure_of_the_app_does_not_damage_the_file(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, version: int, failure: Exception
    ) -> None:
        """Too little memory while the content is upgraded or parsed says nothing about it."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            self.c_Write(repo.m_get_settings_path(), 256, version)
            self.c_Write(repo.m_get_backup_path(), 512, version)
            before = self.c_Files(tmp_path)
            owner, name = (GlobalSettingsModel, "s_FromDictLenient")
            if version != CURRENT:
                owner, name = (SettingsUpgradeV4, "s_Upgrade")
            with monkeypatch.context() as short:
                short.setattr(owner, name, Mock(side_effect=failure))
                assert repo.m_load().m_is_err()
                assert repo.m_save(DefaultSettingsFactory.s_CreateDefaultDocument()).m_is_err()
            assert self.c_Files(tmp_path) == before
            assert repo.m_load().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("text", ["[" * 200_000, '{"global": ' + "[" * 200_000])
    def test_a_file_nested_too_deeply_is_damaged(self, tmp_path: Path, text: str) -> None:
        """No later start could read it either, so it is set aside and the app can save."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            repo.m_get_settings_path().write_text(text, encoding="utf-8")
            loaded = repo.m_load().m_get_data()
            assert loaded is not None
            assert loaded.m_get_origin() == StorageOrigin.FACTORY_DEFAULTS
            assert list(tmp_path.glob("*.corrupt*"))
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("saving", list(SettingsSaving))
    def test_after_a_failed_load_no_change_replaces_the_file(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, saving: SettingsSaving
    ) -> None:
        """The first click saved the defaults over the user's file, the second over the backup."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            self.c_Write(repo.m_get_settings_path(), 256)
            self.c_Write(repo.m_get_backup_path(), 512)
            before = self.c_Files(tmp_path)
            store = PipelineStateStoreService(repository=repo)
            with monkeypatch.context() as held:
                self.c_Hold(held, repo.m_get_settings_path(), reads=99)
                assert store.m_initialize().m_is_err()
            for strength in (-40.0, -41.0):  # the file can be read again by now
                store.m_update_document(
                    lambda document, value=strength: SettingsDocumentEditor.s_ChangeNode(
                        document, NodeIds.GATE, params={"thresh": value}
                    ),
                    saving,
                )
                assert store.m_flush_now().m_is_err()
            store.m_shutdown()
            assert self.c_Files(tmp_path) == before
            notice = store.m_get_sync_status().m_to_dict()["notice"]
            assert notice == StateStoreConstants.MSG_NOTHING_SAVED

            assert store.m_initialize().m_is_ok()
            assert store.m_flush_now().m_is_ok()
            assert store.m_get_sync_status().m_to_dict()["notice"] == ""
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("primary", ["damaged", "missing", "newer"])
    @pytest.mark.parametrize("backup", ["{,", '{"schema_version": 999}'])
    def test_an_unusable_backup_is_kept(self, tmp_path: Path, primary: str, backup: str) -> None:
        """The second save replaced it, and it may be all that is left of the settings."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            if primary == "damaged":
                repo.m_get_settings_path().write_text("{", encoding="utf-8")
            if primary == "newer":
                self.c_Write(repo.m_get_settings_path(), 64, CURRENT + 1)
            repo.m_get_backup_path().write_text(backup, encoding="utf-8")
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok()
            assert store.m_flush_now().m_is_ok() and store.m_flush_now().m_is_ok()
            (kept,) = (name for name, text in self.c_Files(tmp_path).items() if text == backup)
            assert kept in str(store.m_get_sync_status().m_to_dict()["warnings"])
        except Exception:
            raise
        finally:
            pass

    def test_an_unusable_backup_that_cannot_be_renamed_stops_the_saves(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Saving would replace it."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            repo.m_get_backup_path().write_text("{,", encoding="utf-8")

            def Refuse_Rename(_source: Path, _target: Path) -> bool:
                """Fail as for a file that another program holds."""
                raise PermissionError("locked")

            monkeypatch.setattr(os, "replace", Refuse_Rename)
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_err()
            monkeypatch.undo()
            assert store.m_flush_now().m_is_err()
            assert self.c_Files(tmp_path) == {repo.m_get_backup_path().name: "{,"}
        except Exception:
            raise
        finally:
            pass

    def test_text_in_another_encoding_is_damaged_not_held(self, tmp_path: Path) -> None:
        """It can be read, but never used: it is kept under another name as before."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            repo.m_get_settings_path().write_bytes(b"\xff\xfe{\x00}\x00")
            assert repo.m_load().m_is_ok()
            assert list(tmp_path.glob("settings.json.corrupt.*"))
        except Exception:
            raise
        finally:
            pass
