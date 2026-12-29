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
    SettingsSchemaConstants,
    TolerantSettingsLoader,
)
from src.config.import_report_constants.enums import ImportAction
from tests.support.old_settings_file import OldSettingsFile

TIER = SettingsSchemaConstants.REMOVED_HARDWARE_TIER
LAST_WITH_TIER = 10
OLD_VERSIONS = range(SettingsSchemaConstants.CURRENT_SCHEMA_VERSION)


class TestSchemaV11Migration:
    """Files that still name the class load as before and are saved without it."""

    @staticmethod
    def c_SavedFrom(folder: Path, content: dict[str, Any]) -> Any:
        """Start the store on this file, stop it and return what it has saved."""
        try:
            path = folder / "settings.json"
            path.write_text(json.dumps(content), encoding="utf-8")
            store = PipelineStateStoreService(LocalJsonSettingsRepository(config_dir=folder))
            assert store.m_initialize().m_is_ok()
            assert store.m_shutdown().m_is_ok()
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("version", OLD_VERSIONS)
    def test_a_file_of_every_older_version_loads_and_loses_only_the_class(
        self, tmp_path: Path, version: int
    ) -> None:
        """Everything was changed; OldSettingsFile names what an upgrade changes on purpose."""
        try:
            old = OldSettingsFile(version)
            names_tier = TIER in (old.m_content if version == 0 else old.m_content["global"])
            assert names_tier == (version <= LAST_WITH_TIER)
            saved = self.c_SavedFrom(tmp_path, old.m_content)
            assert saved["schema_version"] == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            assert set(saved) == set(old.m_expected)  # no flat key and no other section is left
            for section in ("global", "nodes", "graph", "layout", "ui", "eq_presets"):
                assert saved[section] == old.m_expected[section], section
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("flat_key", "value", "saved_key"),
        [
            ("app_mode", "adv", "app_mode"),
            ("buffer_size", 256, "buffer_size"),
            ("buffer", 256, "buffer_size"),
            ("mic", "My mic", "input_device_name"),
            ("input_device_name", "My mic", "input_device_name"),
        ],
    )
    def test_every_flat_key_of_the_first_files_is_read(
        self, tmp_path: Path, flat_key: str, value: object, saved_key: str
    ) -> None:
        """Those files had no global section."""
        try:
            saved = self.c_SavedFrom(tmp_path, {flat_key: value})
            usual: Any = DefaultSettingsFactory.s_CreateDefaultDocument().m_to_dict()["global"]
            assert usual[saved_key] != value
            expected = {**usual, "usage_profile": "skipped", saved_key: value}
            assert saved["global"] == expected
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
