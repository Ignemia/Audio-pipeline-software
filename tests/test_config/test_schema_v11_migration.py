"""Settings schema 11: the class of the computer is no setting any more."""

import json
from pathlib import Path
from typing import Any

import pytest

from src.config import (
    DefaultSettingsFactory,
    LocalJsonSettingsRepository,
    PipelineStateStoreService,
    SettingsImportReport,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    TolerantSettingsLoader,
)
from src.config.import_report_constants.enums import ImportAction

TIER = SettingsSchemaConstants.REMOVED_HARDWARE_TIER
OLD_VERSIONS = range(SettingsSchemaConstants.CURRENT_SCHEMA_VERSION)


class TestSchemaV11Migration:
    """Files that still name the class load as before and are saved without it."""

    @pytest.mark.parametrize("version", OLD_VERSIONS)
    def test_a_file_of_every_older_version_loads_and_loses_only_the_class(
        self, tmp_path: Path, version: int
    ) -> None:
        """The other global values stay; version 0 has them outside the global section."""
        try:
            values: dict[str, object] = {TIER: "budget", "app_mode": "adv", "buffer_size": 256}
            is_flat = version == SettingsSchemaConstants.SCHEMA_V0
            raw = values if is_flat else {"schema_version": version, "global": values}
            path = tmp_path / "settings.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            store = PipelineStateStoreService(LocalJsonSettingsRepository(config_dir=tmp_path))
            assert store.m_initialize().m_is_ok()
            assert store.m_shutdown().m_is_ok()

            saved: Any = json.loads(path.read_text(encoding="utf-8"))
            assert saved["schema_version"] == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            assert TIER not in saved and TIER not in saved[SettingsJsonKeys.GLOBAL]
            assert saved[SettingsJsonKeys.GLOBAL]["app_mode"] == "adv"
            assert saved[SettingsJsonKeys.GLOBAL]["buffer_size"] == 256
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("version", [None, 9, SettingsSchemaConstants.CURRENT_SCHEMA_VERSION])
    def test_an_import_with_the_class_reports_no_error(self, version: int | None) -> None:
        """Neither refused nor called unknown, whatever version the file says it has."""
        try:
            report = SettingsImportReport()
            raw: dict[str, object] = {"global": {TIER: "quantum", "app_mode": "adv"}}
            if version is not None:
                raw["schema_version"] = version
            current = DefaultSettingsFactory.s_CreateDefaultDocument()
            result = TolerantSettingsLoader().m_load(raw, current, report)
            document = result.m_get_data()
            assert result.m_is_ok() and document is not None
            assert document.m_get_global_settings().m_get_app_mode().value == "adv"
            assert report.m_get_count(ImportAction.REJECTED) == 0
            assert "Unrecognised" not in json.dumps(report.m_to_dict())
        except Exception:
            raise
        finally:
            pass
