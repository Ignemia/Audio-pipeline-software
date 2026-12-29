"""LocalJsonSettingsRepository: what the user wrote is read, or kept beside the new file."""

import json
from pathlib import Path

import pytest

from src.config import (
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
