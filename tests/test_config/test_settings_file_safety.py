"""LocalJsonSettingsRepository: what the user wrote is read, or kept beside the new file."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.config import (
    DefaultSettingsFactory,
    LocalJsonSettingsRepository,
    PipelineStateStoreService,
    SettingsDocumentEditor,
    SettingsSaving,
    SettingsSchemaConstants,
    StorageConstants,
    StorageOrigin,
)
from src.config.settings_version_archive import SettingsVersionArchive
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import NodeIds, StatusCode

CURRENT = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
DAMAGES: tuple[dict[str, object], ...] = (
    {"global": {"buffer_size": "large"}},
    {"nodes": []},
    {"nodes": {"gate": {"enabled": "false"}}},
    {"nodes": {"gate": {"params": 4}}},
    {"graph": {"edges": [{"source_id": "input"}]}},
    {"layout": {"node_positions": {"node-gate": 5}}},
    {"ui": "big"},
)


class TestSettingsFileSafety:
    """Files that were edited by hand, locked or damaged."""

    @staticmethod
    def c_Text(buffer_size: int, version: int = CURRENT) -> str:
        """Return a small settings file."""
        try:
            return json.dumps(
                {"schema_version": version, "global": {"buffer_size": buffer_size}}
            )
        except Exception:
            raise
        finally:
            pass

    def test_a_file_that_cannot_be_checked_does_not_count_as_missing(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Python 3.14 answers False for it, and an older version of the file would be used."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            path = repo.m_get_settings_path()
            path.write_text(self.c_Text(256), encoding="utf-8")
            repo.m_get_backup_path().write_text(self.c_Text(512), encoding="utf-8")
            document = DefaultSettingsFactory.s_CreateDefaultDocument()

            def Refuse_Check(checked: Path) -> os.stat_result:
                """Fail for the settings file, as a folder without permission would."""
                if checked == path:
                    raise PermissionError("no access")
                return os.lstat(checked)

            with monkeypatch.context() as blocked:
                blocked.setattr(Path, "is_file", lambda checked: checked != path)
                blocked.setattr(Path, "lstat", Refuse_Check)
                assert repo.m_load().m_is_err()
                assert repo.m_save(document).m_is_err()
            assert path.read_text(encoding="utf-8") == self.c_Text(256)
        except Exception:
            raise
        finally:
            pass

    def test_a_linked_settings_file_stays_linked(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Settings kept in a dotfiles folder: a save writes there, not over the link.

        The link is acted out, since Windows lets only some users create one.
        """
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path / "cfg")
            link = repo.m_get_settings_path()
            target = tmp_path / "dotfiles" / "settings.json"
            real_path, is_link = os.path.realpath, Path.is_symlink
            document = DefaultSettingsFactory.s_CreateDefaultDocument()

            def Point_Away(path: object, **options: bool) -> str:
                """Lead the settings file to the dotfiles folder."""
                return str(target) if path == link else real_path(str(path), **options)

            with monkeypatch.context() as linked:
                linked.setattr(Path, "is_symlink", lambda path: path == link or is_link(path))
                linked.setattr(os.path, "realpath", Point_Away)
                assert repo.m_save(document).m_is_ok()
            assert "schema_version" in target.read_text(encoding="utf-8")
            assert not link.exists()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("version", [CURRENT, CURRENT + 1])
    def test_a_byte_order_mark_is_skipped(self, tmp_path: Path, version: int) -> None:
        """Notepad and Windows PowerShell write one; the content behind it is fine."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            path = repo.m_get_settings_path()
            path.write_text(self.c_Text(256, version), encoding="utf-8-sig")
            loaded = repo.m_load().m_get_data()
            assert loaded is not None
            assert not list(tmp_path.glob("*.corrupt.*"))
            if version > CURRENT:
                assert (tmp_path / f"settings.v{version}.json").is_file()
                return
            assert loaded.m_get_origin() == StorageOrigin.DISK_PRIMARY
            size = loaded.m_get_document().m_get_global_settings().m_get_buffer_size()
            assert size.value == 256
            assert repo.m_save(loaded.m_get_document()).m_is_ok()
            for written in (path, repo.m_get_backup_path()):
                json.loads(written.read_text(encoding=StorageConstants.UTF8_ENCODING))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Lock(monkeypatch: pytest.MonkeyPatch, path: Path) -> bool:
        """Make every rename of the live file fail, as a program that holds it would."""
        try:
            real_replace = os.replace

            def Refuse_Rename(source: str | Path, target: str | Path) -> bool:
                """Refuse to move the settings file away."""
                if Path(source) == path:
                    raise PermissionError("locked")
                real_replace(source, target)
                return True

            monkeypatch.setattr(os, "replace", Refuse_Rename)
            return True
        except Exception:
            raise
        finally:
            pass

    def test_a_save_keeps_a_file_that_it_cannot_read(self, tmp_path: Path) -> None:
        """A typo made while the app runs must not cost the whole file at the next click."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok() and store.m_flush_now().m_is_ok()
            path = repo.m_get_settings_path()
            broken = path.read_text(encoding="utf-8").replace("{", "{,", 1)
            path.write_text(broken, encoding="utf-8")

            assert store.m_flush_now().m_is_ok()
            (kept,) = tmp_path.glob("settings.json.corrupt.*")
            assert kept.read_text(encoding="utf-8") == broken
            assert json.loads(path.read_text(encoding="utf-8"))["schema_version"] == CURRENT
            assert kept.name in str(store.m_get_sync_status().m_to_dict()["notice"])
        except Exception:
            raise
        finally:
            pass

    def test_an_unreadable_file_that_cannot_be_renamed_is_never_overwritten(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The load says that it stays, and saving fails instead."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            path = repo.m_get_settings_path()
            path.write_text("{,", encoding="utf-8")
            self.c_Lock(monkeypatch, path)
            loaded = repo.m_load().m_get_data()
            assert loaded is not None
            assert any(
                StorageConstants.MSG_QUARANTINE_FAILED in text for text in loaded.m_get_warnings()
            )
            refused = repo.m_save(loaded.m_get_document())
            assert refused.m_is_err()
            assert StorageConstants.MSG_QUARANTINE_FAILED in refused.m_get_message()
            assert path.read_text(encoding="utf-8") == "{,"
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("damage", DAMAGES)
    @pytest.mark.parametrize("version", [CURRENT, CURRENT - 1])
    def test_a_file_with_an_unusable_part_is_kept_and_named(
        self, tmp_path: Path, damage: dict[str, object], version: int
    ) -> None:
        """The next save would write the default over the user's value for good."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            path = repo.m_get_settings_path()
            text = json.dumps({"schema_version": version, **damage})
            for _ in range(2):
                path.write_text(text, encoding="utf-8")
                store = PipelineStateStoreService(repository=repo)
                assert store.m_initialize().m_is_ok()
                status = store.m_get_sync_status().m_to_dict()
                (kept,) = tmp_path.glob("settings.damaged-settings*.json")
                assert kept.name in str(status["notice"])
                assert ("settings.v" in str(status["notice"])) == (version < CURRENT)
                assert kept.read_text(encoding="utf-8") == text
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_SaveTwiceFromBackup(folder: Path, backup_text: str, main_text: str) -> str:
        """Start with this .bak file and save twice; return the notice for the user."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=folder)
            repo.m_get_backup_path().write_text(backup_text, encoding="utf-8")
            if main_text:
                repo.m_get_settings_path().write_text(main_text, encoding="utf-8")
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok()
            for _ in range(2):
                assert store.m_flush_now().m_is_ok()
            assert repo.m_get_backup_path().read_text(encoding="utf-8") != backup_text
            return str(store.m_get_sync_status().m_to_dict()["notice"])
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("damage", DAMAGES)
    @pytest.mark.parametrize("version", [CURRENT, CURRENT - 1])
    @pytest.mark.parametrize(
        "main_text",
        ["", "{,", json.dumps({"schema_version": CURRENT + 1})],
        ids=["missing", "damaged", "newer"],
    )
    def test_a_backup_with_an_unusable_part_is_kept_when_it_is_used(
        self, tmp_path: Path, damage: dict[str, object], version: int, main_text: str
    ) -> None:
        """The second save replaces the .bak file, and with it the only copy of the values."""
        try:
            text = json.dumps({"schema_version": version, **damage})
            notice = self.c_SaveTwiceFromBackup(tmp_path, text, main_text)
            (kept,) = tmp_path.glob("settings.damaged-settings*.json")
            assert kept.read_text(encoding="utf-8") == text
            assert kept.name in notice
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("main_text", ["", "{,"], ids=["missing", "damaged"])
    def test_a_backup_of_an_older_version_is_kept_when_it_is_used(
        self, tmp_path: Path, main_text: str
    ) -> None:
        """After an update of the app the .bak file is the one of the old version."""
        try:
            text = self.c_Text(256, CURRENT - 1)
            notice = self.c_SaveTwiceFromBackup(tmp_path, text, main_text)
            kept = tmp_path / f"settings.v{CURRENT - 1}.json"
            assert kept.read_text(encoding="utf-8") == text
            assert kept.name in notice
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("has_backup", [True, False])
    def test_the_user_is_told_about_a_damaged_file(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, has_backup: bool
    ) -> None:
        """The notice names the kept file and what is used now; the log has every warning."""
        try:
            logged: list[str] = []

            def Take_Warning(message: str, _category: RuntimeEventCategory) -> bool:
                """Remember what would go to the log."""
                logged.append(message)
                return True

            monkeypatch.setattr(RuntimeLog, "s_Warning", Take_Warning)
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            repo.m_get_settings_path().write_text("{,", encoding="utf-8")
            if has_backup:
                repo.m_get_backup_path().write_text(self.c_Text(256), encoding="utf-8")
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok()

            (kept,) = tmp_path.glob("settings.json.corrupt.*")
            status = store.m_get_sync_status().m_to_dict()
            message = (
                StorageConstants.MSG_DAMAGED_BACKUP_USED
                if has_backup
                else StorageConstants.MSG_DAMAGED_DEFAULTS_USED
            )
            assert status["notice"] == message.format(name=kept.name)
            assert logged and logged == status["warnings"]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "value", [float("inf"), "x" * StorageConstants.MAX_SETTINGS_FILE_BYTES]
    )
    def test_a_value_that_no_file_can_hold_is_never_saved(
        self, tmp_path: Path, value: object
    ) -> None:
        """The file could not be loaded at the next start, and all later changes were lost."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok() and store.m_flush_now().m_is_ok()
            refused = store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeNode(
                    document, NodeIds.ANC_FILTER, params={"strength": value}
                ),
                SettingsSaving.NOW_OR_NEXT,
            )
            assert refused.m_get_code() == StatusCode.INVALID_PARAMETER

            assert store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeNode(
                    document, NodeIds.GATE, params={"thresh": -35.5}
                )
            ).m_is_ok()
            loaded = LocalJsonSettingsRepository(config_dir=tmp_path).m_load().m_get_data()
            assert loaded is not None
            assert loaded.m_get_origin() == StorageOrigin.DISK_PRIMARY
            gate = loaded.m_get_document().m_get_nodes()[NodeIds.GATE]
            assert gate.m_get_params()["thresh"] == -35.5
        except Exception:
            raise
        finally:
            pass

    def test_a_number_that_is_too_large_is_refused_like_infinity(self, tmp_path: Path) -> None:
        """As a value it would be infinite, and nothing could be saved any more."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            text = self.c_Text(256).replace(
                "}}", '}, "nodes": {"gate": {"params": {"hold": 1e999}}}}'
            )
            repo.m_get_settings_path().write_text(text, encoding="utf-8")
            assert repo.m_load().m_is_ok()
            (kept,) = tmp_path.glob("settings.json.corrupt.*")
            assert kept.read_text(encoding="utf-8") == text
        except Exception:
            raise
        finally:
            pass

    def test_files_set_aside_within_one_second_are_all_kept(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """With the same time in every name a counter has to keep them apart."""
        try:
            moment = datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc)
            monkeypatch.setattr(
                "src.config.settings_version_archive.settings_version_archive.datetime",
                SimpleNamespace(now=lambda _zone: moment),
            )
            live = tmp_path / "settings.json"
            archive = SettingsVersionArchive(live)
            names: list[str] = []
            texts = ["newer 1", "newer 2", "newer 3", "corrupt 1", "corrupt 2"]
            for text in texts:
                live.write_text(text, encoding="utf-8")
                moved = (
                    archive.m_set_aside(CURRENT + 1)
                    if text.startswith("newer")
                    else archive.m_quarantine_corrupt()
                )
                assert moved.m_is_ok(), moved.m_get_message()
                names.append(str(moved.m_get_data()))
            assert [(tmp_path / name).read_text(encoding="utf-8") for name in names] == texts
        except Exception:
            raise
        finally:
            pass
