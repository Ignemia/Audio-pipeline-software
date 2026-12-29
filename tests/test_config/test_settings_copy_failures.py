"""LocalJsonSettingsRepository when the safety copy of a settings file cannot be written."""

import json
from pathlib import Path

import pytest

from src.common import AtomicFileWriter
from src.config import (
    LocalJsonSettingsRepository,
    SettingsSchemaConstants,
    StorageConstants,
)

CURRENT = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION


class TestSettingsCopyFailures:
    """Only the copy fails, as with a full quota for new files; the saves go on."""

    @staticmethod
    def c_RefuseCopies(monkeypatch: pytest.MonkeyPatch, repo: LocalJsonSettingsRepository) -> bool:
        """Let the settings file and its .bak be written, and nothing beside them."""
        try:
            real_write = AtomicFileWriter.s_Write
            allowed = (repo.m_get_settings_path(), repo.m_get_backup_path())

            def write(target: Path, payload: bytes) -> bool:
                """Refuse a new file."""
                try:
                    if target not in allowed:
                        raise OSError(f"no room for {target.name}")
                    return real_write(target, payload)
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(AtomicFileWriter, "s_Write", write)
            return True
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("content", "message", "place"),
        [
            (
                {"global": {"buffer_size": "large"}},
                StorageConstants.MSG_SETTINGS_NOT_KEPT,
                "notice",
            ),
            (
                {"eq_presets": {"own": [{"id": "p-bad"}], "hidden": []}},
                StorageConstants.MSG_PRESETS_NOT_KEPT,
                "warning",
            ),
            (
                {"nodes": {"eq": {"params": {"gains": [1.0, "loud"]}}}},
                StorageConstants.MSG_CURVE_NOT_KEPT,
                "warning",
            ),
            (
                {"schema_version": CURRENT - 1, "global": {"buffer_size": 256}},
                StorageConstants.MSG_UPGRADED_NO_COPY,
                "notice after the save",
            ),
            (
                {"global": {"buffer_size": 256}},
                StorageConstants.MSG_OUTSIDE_NOT_KEPT,
                "notice of the save",
            ),
        ],
        ids=["settings", "presets", "curve", "upgrade", "outside"],
    )
    def test_the_user_is_told_and_the_backup_holds_the_old_text(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        content: dict[str, object],
        message: str,
        place: str,
    ) -> None:
        """The second save replaces the .bak file, but not one of an earlier version."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            path, backup = repo.m_get_settings_path(), repo.m_get_backup_path()
            self.c_RefuseCopies(monkeypatch, repo)
            old_text = json.dumps({"schema_version": CURRENT, **content})
            is_changed_outside = message == StorageConstants.MSG_OUTSIDE_NOT_KEPT
            if not is_changed_outside:
                path.write_text(old_text, encoding="utf-8")
            loaded = repo.m_load().m_get_data()
            assert loaded is not None
            if is_changed_outside:
                path.write_text(old_text, encoding="utf-8")  # the app has not read this one
            first = repo.m_save(loaded.m_get_document()).m_get_data()
            assert first is not None
            told = {
                "notice": loaded.m_get_notice(),
                "warning": "\n".join(loaded.m_get_warnings()),
                "notice after the save": loaded.m_get_notice_after_save(),
                "notice of the save": first.m_get_notice(),
            }
            assert message in told[place]
            assert backup.read_text(encoding="utf-8") == old_text
            saved = path.read_text(encoding="utf-8")
            assert saved != old_text

            second = repo.m_save(loaded.m_get_document()).m_get_data()
            assert second is not None and second.m_get_notice() == ""
            is_upgrade = message == StorageConstants.MSG_UPGRADED_NO_COPY
            assert backup.read_text(encoding="utf-8") == (old_text if is_upgrade else saved)
            assert {item.name for item in tmp_path.iterdir()} == {path.name, backup.name}
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("is_restarted", [False, True], ids=["same run", "next start"])
    def test_the_copy_of_an_old_file_is_tried_again_before_the_backup_is_replaced(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, is_restarted: bool
    ) -> None:
        """As soon as a copy can be made it is, and the .bak file rotates again."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            path, backup = repo.m_get_settings_path(), repo.m_get_backup_path()
            old_text = json.dumps({"schema_version": CURRENT - 1, "global": {"buffer_size": 256}})
            path.write_text(old_text, encoding="utf-8")
            with monkeypatch.context() as refusing:
                self.c_RefuseCopies(refusing, repo)
                loaded = repo.m_load().m_get_data()
                assert loaded is not None
                assert repo.m_save(loaded.m_get_document()).m_is_ok()
            if is_restarted:
                repo = LocalJsonSettingsRepository(config_dir=tmp_path)
                loaded = repo.m_load().m_get_data()
                assert loaded is not None
            saved = path.read_text(encoding="utf-8")
            assert repo.m_save(loaded.m_get_document()).m_is_ok()
            copy = tmp_path / f"settings.v{CURRENT - 1}.json"
            assert copy.read_text(encoding="utf-8") == old_text
            assert backup.read_text(encoding="utf-8") == saved
        except Exception:
            raise
        finally:
            pass
