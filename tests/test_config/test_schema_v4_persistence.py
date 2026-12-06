"""Persistence and backup rotation tests for V3 -> V4 settings migration."""

import json
from pathlib import Path

from src.config import (
    DefaultSettingsFactory,
    LocalJsonSettingsRepository,
    PipelineStateStoreService,
    SettingsJsonKeys,
    SettingsSchemaConstants,
)
from tests.support.v4_migration_test_data import V4MigrationTestData


class TestSchemaV4Persistence:
    """A V3 settings.json on disk is migrated on load and rewritten as V4 with a V3 backup."""

    def test_v3_file_on_disk_loads_as_v4_and_state_store_rewrites_with_v3_backup(
        self,
        tmp_path: Path,
    ) -> None:
        """Verify disk V3 settings migrate on load, rotate V3 backup, and persist V4."""
        try:
            data = V4MigrationTestData
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            raw = data.c_V3Doc(comp=data.LEGACY_COMP, limiter=data.LEGACY_LIMITER)
            repo.m_get_settings_path().write_text(json.dumps(raw), encoding="utf-8")

            outcome = repo.m_load().m_get_data()
            assert outcome is not None
            assert outcome.m_was_migrated() is True
            assert outcome.m_get_document().m_get_active_nodes() == data.V4_TEST_ENV_NODES

            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok()
            on_disk = json.loads(repo.m_get_settings_path().read_text(encoding="utf-8"))
            assert (
                on_disk[SettingsJsonKeys.SCHEMA_VERSION]
                == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            )
            assert on_disk[SettingsJsonKeys.GRAPH][SettingsJsonKeys.ACTIVE_NODES] == (
                data.V4_TEST_ENV_NODES
            )
            comp_disk = on_disk[SettingsJsonKeys.NODES]["comp"][SettingsJsonKeys.PARAMS]
            assert comp_disk == DefaultSettingsFactory.DEFAULT_NODE_PARAMS["comp"]

            backup = json.loads(repo.m_get_backup_path().read_text(encoding="utf-8"))
            assert backup[SettingsJsonKeys.SCHEMA_VERSION] == SettingsSchemaConstants.SCHEMA_V3
            assert store.m_shutdown().m_is_ok()
        except Exception:
            raise
        finally:
            pass
