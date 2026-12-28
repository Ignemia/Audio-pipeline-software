"""Unit and stress tests for LocalJsonSettingsRepository, path resolver, and crash recovery."""

import concurrent.futures
import json
import subprocess
import sys
from pathlib import Path

import pytest

from src.config import (
    DefaultSettingsFactory,
    InMemorySettingsRepository,
    LocalJsonSettingsRepository,
    SettingsJsonKeys,
    SettingsPathResolver,
    SettingsSchemaConstants,
    StorageOrigin,
    UserSettingsDocument,
)


class TestLocalSettingsStorage:
    """Validates OS path resolution, atomic writes, backup rotation, and corruption recovery."""

    def test_standalone_src_config_import_has_no_circular_import(self) -> None:
        """Verify importing src.config cleanly in a fresh Python interpreter succeeds."""
        try:
            proc = subprocess.run(
                [sys.executable, "-c", "import src.config; print('STANDALONE_IMPORT_OK')"],
                capture_output=True,
                text=True,
                cwd=Path(__file__).resolve().parents[2],
                timeout=60,
                check=False,
            )
            assert proc.returncode == 0, proc.stderr
            assert "STANDALONE_IMPORT_OK" in proc.stdout
        except Exception:
            raise
        finally:
            pass

    def test_first_boot_defaults_atomic_backup_rotation_and_delete(
        self,
        tmp_path: Path,
    ) -> None:
        """Verify factory fallback on first boot, .bak rotation, primary reload, and delete."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            assert repo.m_exists() is False

            first_load = repo.m_load()
            assert first_load.m_is_ok()
            outcome = first_load.m_get_data()
            assert outcome is not None
            assert outcome.m_get_origin() == StorageOrigin.FACTORY_DEFAULTS

            doc1 = DefaultSettingsFactory.s_CreateDefaultDocument()
            assert repo.m_save(doc1).m_is_ok()
            assert repo.m_get_settings_path().is_file()
            assert repo.m_get_backup_path().is_file() is False

            raw2 = doc1.m_to_dict()
            global2 = raw2[SettingsJsonKeys.GLOBAL]
            assert isinstance(global2, dict)
            global2[SettingsJsonKeys.BUFFER_SIZE] = 64
            parsed2 = UserSettingsDocument.s_FromDict(raw2).m_get_data()
            assert parsed2 is not None
            assert repo.m_save(parsed2).m_is_ok()
            assert repo.m_get_backup_path().is_file()

            loaded2 = repo.m_load().m_get_data()
            assert loaded2 is not None
            assert loaded2.m_get_origin() == StorageOrigin.DISK_PRIMARY
            assert (
                loaded2.m_get_document().m_get_global_settings().m_get_buffer_size().value == 64
            )

            assert repo.m_delete().m_is_ok()
            assert repo.m_get_settings_path().exists() is False
            assert repo.m_get_backup_path().exists() is False
        except Exception:
            raise
        finally:
            pass

    def test_corrupt_and_nan_primary_quarantine_and_backup_recovery(
        self,
        tmp_path: Path,
    ) -> None:
        """Verify corrupt primary JSON quarantine and clean fallback to .bak / defaults."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            doc1 = DefaultSettingsFactory.s_CreateDefaultDocument()
            raw1 = doc1.m_to_dict()
            global1 = raw1[SettingsJsonKeys.GLOBAL]
            assert isinstance(global1, dict)
            global1[SettingsJsonKeys.BUFFER_SIZE] = 256
            parsed1 = UserSettingsDocument.s_FromDict(raw1).m_get_data()
            assert parsed1 is not None
            assert repo.m_save(parsed1).m_is_ok()
            assert repo.m_save(parsed1).m_is_ok()

            nan_json = (
                '{"schema_version": 1, "layout": {"node_positions": {"node-gate": '
                '{"x": NaN, "y": 5}}}}'
            )
            repo.m_get_settings_path().write_text(nan_json, encoding="utf-8")

            recovered = repo.m_load().m_get_data()
            assert recovered is not None
            assert recovered.m_get_origin() == StorageOrigin.DISK_BACKUP
            assert (
                recovered.m_get_document().m_get_global_settings().m_get_buffer_size().value == 256
            )
            assert any("corrupted" in w.lower() for w in recovered.m_get_warnings())

            quarantined_files = list(tmp_path.glob("settings.json.corrupt.*"))
            assert len(quarantined_files) == 1

            assert repo.m_get_settings_path().exists() is False
            missing_rec = repo.m_load().m_get_data()
            assert missing_rec is not None
            assert missing_rec.m_get_origin() == StorageOrigin.DISK_BACKUP
            assert any("missing" in w.lower() for w in missing_rec.m_get_warnings())

            repo.m_get_backup_path().write_text("[]", encoding="utf-8")
            fallback = repo.m_load().m_get_data()
            assert fallback is not None
            assert fallback.m_get_origin() == StorageOrigin.FACTORY_DEFAULTS
            assert (
                fallback.m_get_document().m_get_global_settings().m_get_buffer_size().value == 128
            )
        except Exception:
            raise
        finally:
            pass

    def test_oversized_file_guard_and_path_resolver_priority(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Verify config dir override precedence and oversized settings file rejection."""
        try:
            override_dir = tmp_path / "cli_override"
            env_dir = tmp_path / "env_dir"
            monkeypatch.setenv(SettingsSchemaConstants.ENV_CONFIG_DIR, str(env_dir))

            assert SettingsPathResolver.s_ResolveConfigDir(override_dir) == override_dir.resolve()
            assert SettingsPathResolver.s_ResolveConfigDir(None) == env_dir.resolve()

            monkeypatch.delenv(SettingsSchemaConstants.ENV_CONFIG_DIR, raising=False)
            monkeypatch.delenv(SettingsSchemaConstants.FORMER_ENV_CONFIG_DIR, raising=False)
            default_os_dir = SettingsPathResolver.s_ResolveConfigDir(None)
            assert default_os_dir.name.lstrip(".") == SettingsSchemaConstants.APP_DIR_NAME

            repo = LocalJsonSettingsRepository(config_dir=override_dir)
            override_dir.mkdir(parents=True, exist_ok=True)
            oversized_bytes = b" " * (SettingsSchemaConstants.MAX_SETTINGS_FILE_BYTES + 128)
            repo.m_get_settings_path().write_bytes(oversized_bytes)
            out = repo.m_load().m_get_data()
            assert out is not None
            assert out.m_get_origin() == StorageOrigin.FACTORY_DEFAULTS
            assert any("2 MiB" in w for w in out.m_get_warnings())
        except Exception:
            raise
        finally:
            pass

    def test_in_memory_repository_and_concurrent_writes(self, tmp_path: Path) -> None:
        """Verify InMemorySettingsRepository API and atomic disk saves across threads."""
        try:
            mem = InMemorySettingsRepository()
            assert mem.m_exists() is False
            first = mem.m_load().m_get_data()
            assert first is not None
            assert first.m_get_origin() == StorageOrigin.FACTORY_DEFAULTS

            doc = DefaultSettingsFactory.s_CreateDefaultDocument()
            assert mem.m_save(doc).m_is_ok()
            assert mem.m_exists() is True
            second = mem.m_load().m_get_data()
            assert second is not None
            assert second.m_get_origin() == StorageOrigin.MEMORY
            assert mem.m_delete().m_is_ok()
            assert mem.m_exists() is False

            repo = LocalJsonSettingsRepository(config_dir=tmp_path)

            def _worker(idx: int) -> bool:
                """Serialize and save mutated window width from worker pool thread."""
                try:
                    raw = doc.m_to_dict()
                    raw_ui = raw[SettingsJsonKeys.UI]
                    assert isinstance(raw_ui, dict)
                    raw_ui[SettingsJsonKeys.WINDOW_WIDTH] = 800 + (idx % 50)
                    d = UserSettingsDocument.s_FromDict(raw).m_get_data()
                    assert d is not None
                    return repo.m_save(d).m_is_ok()
                except Exception:
                    raise
                finally:
                    pass

            with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
                results = list(pool.map(_worker, range(24)))
            assert all(results)
            written = {800 + (idx % 50) for idx in range(24)}
            for path in (repo.m_get_settings_path(), repo.m_get_backup_path()):
                parsed = json.loads(path.read_text(encoding="utf-8"))
                assert (
                    parsed[SettingsJsonKeys.SCHEMA_VERSION]
                    == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
                )
                assert parsed[SettingsJsonKeys.UI][SettingsJsonKeys.WINDOW_WIDTH] in written
            assert sorted(tmp_path.iterdir()) == sorted(
                [repo.m_get_settings_path(), repo.m_get_backup_path()]
            )
        except Exception:
            raise
        finally:
            pass
