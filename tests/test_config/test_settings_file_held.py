"""A settings file that another program holds is neither replaced nor called damaged."""

import json
from pathlib import Path

import pytest

from src.config import (
    DefaultSettingsFactory,
    LocalJsonSettingsRepository,
    SettingsSchemaConstants,
    StorageOrigin,
)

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
