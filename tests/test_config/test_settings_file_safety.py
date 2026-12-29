"""LocalJsonSettingsRepository: what the user wrote is read, or kept beside the new file."""

import json
import os
from pathlib import Path

import pytest

from src.config import (
    DefaultSettingsFactory,
    LocalJsonSettingsRepository,
    SettingsSchemaConstants,
    StorageConstants,
    StorageOrigin,
)

CURRENT = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION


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
