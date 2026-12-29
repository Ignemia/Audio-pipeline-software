"""Settings files across app versions: nothing the user set up is ever lost."""

import json
import os
from pathlib import Path

import pytest

from src import AppMetadata
from src.config import (
    LocalJsonSettingsRepository,
    PipelineStateStoreService,
    SettingsSchemaConstants,
    StateStoreConstants,
    StorageConstants,
    StorageOrigin,
)
from tests.support.refusing_settings_repository import RefusingSettingsRepository

CURRENT = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION


class TestSettingsUpgradeFiles:
    """Upgrading, going back to an older version, and upgrading again."""

    @staticmethod
    def c_Write(path: Path, version: int, buffer_size: int) -> str:
        """Write a small settings file of some version and return its text."""
        try:
            text = json.dumps(
                {
                    "schema_version": version,
                    "global": {"buffer_size": buffer_size, "input_device_name": "My mic"},
                    "nodes": {"denoise": {"enabled": True, "params": {"model": "DeepFilterNet"}}},
                }
            )
            path.write_text(text, encoding="utf-8")
            return text
        except Exception:
            raise
        finally:
            pass

    def test_old_file_survives_every_later_save(self, tmp_path: Path) -> None:
        """The copy stays as it was; the user is told once; the values carry over."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            old = self.c_Write(repo.m_get_settings_path(), 4, 256)
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok()
            for _ in range(3):
                assert store.m_flush_now().m_is_ok()
            assert (tmp_path / "settings.v4.json").read_text(encoding="utf-8") == old
            saved = json.loads(repo.m_get_settings_path().read_text(encoding="utf-8"))
            assert saved["schema_version"] == CURRENT
            assert saved["global"]["buffer_size"] == 256
            assert saved["global"]["input_device_name"] == "My mic"
            assert saved["global"]["usage_profile"] == "skipped"
            assert "settings.v4.json" in str(store.m_get_sync_status().m_to_dict()["notice"])
            again = PipelineStateStoreService(repository=repo)
            assert again.m_initialize().m_is_ok()
            assert again.m_get_sync_status().m_to_dict()["notice"] == ""
        except Exception:
            raise
        finally:
            pass

    def test_upgrade_that_cannot_be_saved_keeps_one_copy_and_says_nothing(
        self, tmp_path: Path
    ) -> None:
        """Every start upgrades again; it must not pile up copies or repeat the notice."""
        try:
            repo = RefusingSettingsRepository(tmp_path)
            old = self.c_Write(repo.m_get_settings_path(), 4, 256)
            repo.m_is_full = True
            for _ in range(3):
                store = PipelineStateStoreService(repository=repo)
                assert store.m_initialize().m_is_ok()
                assert store.m_get_sync_status().m_to_dict()["notice"] == ""
            assert repo.m_get_settings_path().read_text(encoding="utf-8") == old
            assert [item.name for item in tmp_path.glob("settings.v4*.json")] == [
                "settings.v4.json"
            ]
        except Exception:
            raise
        finally:
            pass

    def test_a_save_names_the_app_version_that_wrote_the_file(self, tmp_path: Path) -> None:
        """After an app update the file must not keep the version that created it."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            path = repo.m_get_settings_path()
            path.write_text(
                json.dumps({"schema_version": CURRENT, "app_version": "0.0.1"}), encoding="utf-8"
            )
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok()
            assert store.m_flush_now().m_is_ok()
            saved = json.loads(path.read_text(encoding="utf-8"))
            assert saved["app_version"] == AppMetadata.VERSION
        except Exception:
            raise
        finally:
            pass

    def test_second_upgrade_keeps_both_copies(self, tmp_path: Path) -> None:
        """An older app may have written defaults in between; the first copy is not replaced."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            first = self.c_Write(repo.m_get_settings_path(), 4, 256)
            assert repo.m_load().m_is_ok()
            second = self.c_Write(repo.m_get_settings_path(), 4, 1024)
            assert repo.m_load().m_is_ok()
            kept = {item.read_text(encoding="utf-8") for item in tmp_path.glob("settings.v4*.json")}
            assert kept == {first, second}
        except Exception:
            raise
        finally:
            pass

    def test_newer_file_is_set_aside_and_own_settings_return(self, tmp_path: Path) -> None:
        """Going back: not "corrupt", nothing overwritten, the last own settings are used."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            newer = self.c_Write(repo.m_get_settings_path(), CURRENT + 1, 64)
            self.c_Write(repo.m_get_backup_path(), CURRENT + 1, 64)
            self.c_Write(tmp_path / f"settings.v{CURRENT}.json", CURRENT, 512)
            loaded = repo.m_load()
            assert loaded.m_get_message() == StorageConstants.MSG_NEWER_SET_ASIDE
            outcome = loaded.m_get_data()
            assert outcome is not None
            assert outcome.m_get_origin() == StorageOrigin.DISK_BACKUP
            size = outcome.m_get_document().m_get_global_settings().m_get_buffer_size()
            assert size.value == 512
            aside = tmp_path / f"settings.v{CURRENT + 1}.json"
            assert aside.read_text(encoding="utf-8") == newer
            assert aside.name in outcome.m_get_notice()
            assert not list(tmp_path.glob("*.corrupt.*"))
        except Exception:
            raise
        finally:
            pass

    def test_going_back_to_an_older_backup_keeps_its_text(self, tmp_path: Path) -> None:
        """The .bak of an earlier version is upgraded too: it is copied, and the user is told."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            self.c_Write(repo.m_get_settings_path(), CURRENT + 1, 64)
            old = self.c_Write(repo.m_get_backup_path(), 4, 256)
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok()
            for _ in range(2):
                assert store.m_flush_now().m_is_ok()
            copy = tmp_path / "settings.v4.json"
            assert copy.read_text(encoding="utf-8") == old
            notice = str(store.m_get_sync_status().m_to_dict()["notice"])
            assert StorageConstants.MSG_UPGRADED.format(name=copy.name) in notice
            assert f"settings.v{CURRENT + 1}.json" in notice
        except Exception:
            raise
        finally:
            pass

    def test_going_back_takes_the_copy_written_last(self, tmp_path: Path) -> None:
        """Not the one with the highest version: that one may hold settings of months ago."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            self.c_Write(repo.m_get_settings_path(), CURRENT + 1, 64)
            older, newer = tmp_path / f"settings.v{CURRENT}.json", tmp_path / "settings.v4.json"
            self.c_Write(older, CURRENT, 512)
            self.c_Write(newer, 4, 1024)
            os.utime(older, (1_700_000_000, 1_700_000_000))
            os.utime(newer, (1_710_000_000, 1_710_000_000))
            outcome = repo.m_load().m_get_data()
            assert outcome is not None
            assert outcome.m_get_origin() == StorageOrigin.DISK_BACKUP
            size = outcome.m_get_document().m_get_global_settings().m_get_buffer_size()
            assert size.value == 1024
        except Exception:
            raise
        finally:
            pass

    def test_newer_file_without_own_settings_gives_defaults(self, tmp_path: Path) -> None:
        """The defaults are used, and saving them does not touch the newer file."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            path = repo.m_get_settings_path()
            newer = self.c_Write(path, CURRENT + 1, 64)
            outcome = repo.m_load().m_get_data()
            assert outcome is not None
            assert outcome.m_get_origin() == StorageOrigin.FACTORY_DEFAULTS
            assert "default settings" in outcome.m_get_notice()
            path.write_text(newer, encoding="utf-8")  # a newer app saved while this one ran
            assert repo.m_save(outcome.m_get_document()).m_is_ok()
            kept = [item.read_text(encoding="utf-8") for item in tmp_path.glob("settings.v*.json")]
            assert kept == [newer, newer]
        except Exception:
            raise
        finally:
            pass

    def test_newer_file_that_cannot_be_renamed_is_never_overwritten(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A locked file of a newer version: not quarantined, and saving fails instead."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            path = repo.m_get_settings_path()
            newer = self.c_Write(path, CURRENT + 1, 64)
            real_replace = os.replace

            def Refuse_Rename(source: str | Path, target: str | Path) -> bool:
                """Fail for the live file only, as a lock on it would."""
                if Path(source) == path:
                    raise PermissionError("locked")
                real_replace(source, target)
                return True

            monkeypatch.setattr(os, "replace", Refuse_Rename)
            outcome = repo.m_load().m_get_data()
            assert outcome is not None
            assert outcome.m_get_origin() == StorageOrigin.FACTORY_DEFAULTS
            assert repo.m_save(outcome.m_get_document()).m_is_err()
            assert path.read_text(encoding="utf-8") == newer
            assert not list(tmp_path.glob("*.corrupt.*"))
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("version", [CURRENT + 1, "broken"])
    def test_a_file_held_for_a_moment_is_still_set_aside(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, version: object
    ) -> None:
        """A virus scanner holds the file once: the newer or corrupt file is renamed anyway."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            path = repo.m_get_settings_path()
            path.write_text(json.dumps({"schema_version": version}), encoding="utf-8")
            real_replace = os.replace
            held: list[Path] = []

            def Hold_Once(source: str | Path, target: str | Path) -> None:
                """Refuse the first rename of the live file only."""
                if Path(source) == path and not held:
                    held.append(path)
                    raise PermissionError("held by a scanner")
                real_replace(source, target)

            monkeypatch.setattr(os, "replace", Hold_Once)
            assert repo.m_load().m_is_ok()
            assert held == [path]
            assert not path.exists()
        except Exception:
            raise
        finally:
            pass

    def test_a_load_that_fails_says_so(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, logged_failures: list[str]
    ) -> None:
        """The error names what went wrong, not that the store was initialized."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)

            def Broken_Load() -> None:
                """Fail as an unexpected error inside loading would."""
                raise OSError("disk gone")

            monkeypatch.setattr(repo, "m_load", Broken_Load)
            result = PipelineStateStoreService(repository=repo).m_initialize()
            assert result.m_get_message().startswith(StateStoreConstants.MSG_LOAD_FAILED)
            assert "disk gone" not in result.m_get_message()
            assert any("disk gone" in entry for entry in logged_failures)
        except Exception:
            raise
        finally:
            pass

    def test_a_save_that_fails_unexpectedly_names_the_action(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, logged_failures: list[str]
    ) -> None:
        """A bare "disk gone" would not say what was being tried."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            store = PipelineStateStoreService(repository=repo)

            def Broken_Save(_document: object) -> None:
                """Fail as an unexpected error inside saving would."""
                raise OSError("disk gone")

            monkeypatch.setattr(repo, "m_save", Broken_Save)
            result = store.m_flush_now()
            assert result.m_get_message().startswith(StateStoreConstants.MSG_FLUSH_FAILED)
            assert "disk gone" not in result.m_get_message()
            assert any("disk gone" in entry for entry in logged_failures)
        except Exception:
            raise
        finally:
            pass
