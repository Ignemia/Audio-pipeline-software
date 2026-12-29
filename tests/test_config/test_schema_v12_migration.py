"""Settings schema 12: there is one list of ready-made setups."""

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
    UserSettingsDocument,
)
from src.config.import_report_constants.enums import ImportAction
from tests.support.old_settings_file import OldSettingsFile

PRESET = SettingsSchemaConstants.REMOVED_OVERARCHING
OLD_PRESETS = (
    "close_balanced",
    "close_noisy",
    "close_construction",
    "far_quiet",
    "far_noisy",
    "broadcast_pro",
)


class TestSchemaV12Migration:
    """The preset of the settings page goes; what is heard stays."""

    @staticmethod
    def c_OldFile(preset: object, profile: str) -> dict[str, Any]:
        """Return a schema 11 file in which every value was changed."""
        try:
            content = OldSettingsFile(11).m_content
            content["global"].update({PRESET: preset, "usage_profile": profile})
            return content
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("preset", "profile", "expected"),
        [
            *((preset, "meetings", "skipped") for preset in OLD_PRESETS),
            *((preset, "", "") for preset in OLD_PRESETS),
            ("far_quiet", "skipped", "skipped"),
            ("custom", "meetings", "meetings"),
            ("custom", "", ""),
            (None, "meetings", "meetings"),
        ],
    )
    def test_only_the_preset_goes(
        self, tmp_path: Path, preset: object, profile: str, expected: str
    ) -> None:
        """No value of a filter changes; the page shows Custom, or asks a question still open."""
        try:
            old = self.c_OldFile(preset, profile)
            path = tmp_path / "settings.json"
            path.write_text(json.dumps(old), encoding="utf-8")
            store = PipelineStateStoreService(LocalJsonSettingsRepository(config_dir=tmp_path))
            assert store.m_initialize().m_is_ok()
            assert store.m_shutdown().m_is_ok()
            saved = json.loads(path.read_text(encoding="utf-8"))
            assert saved["schema_version"] == 12
            wanted = {key: value for key, value in old["global"].items() if key != PRESET}
            assert saved["global"] == {**wanted, "usage_profile": expected}
            for section in ("nodes", "graph", "layout", "ui", "eq_presets"):
                assert saved[section] == old[section], section
            kept = json.loads((tmp_path / "settings.v11.json").read_text(encoding="utf-8"))
            assert kept == old
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Import(
        raw: dict[str, Any], profile: str = "meetings"
    ) -> tuple[UserSettingsDocument, SettingsImportReport]:
        """Import a file into factory settings on which this setup is in use."""
        try:
            base = DefaultSettingsFactory.s_CreateDefaultDocument()
            shared = base.m_get_global_settings().m_with_updates({"usage_profile": profile})
            report = SettingsImportReport()
            result = TolerantSettingsLoader().m_load(
                raw, base.m_with_updates(global_settings=shared.m_get_data()), report
            )
            document = result.m_get_data()
            assert document is not None, result.m_get_message()
            return document, report
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("version", [None, 11, 12])
    def test_an_import_skips_the_preset_and_says_so(self, version: int | None) -> None:
        """It is neither refused nor silently lost."""
        try:
            raw: dict[str, Any] = {"global": {PRESET: "far_quiet", "app_mode": "adv"}}
            if version is not None:
                raw["schema_version"] = version
            document, report = self.c_Import(raw)
            assert document.m_get_global_settings().m_get_app_mode().value == "adv"
            assert report.m_get_count(ImportAction.REJECTED) == 0
            entries: Any = report.m_to_dict()["entries"]
            lines = [line for line in entries if PRESET in line["path"]]
            assert [line["action"] for line in lines] == [ImportAction.SKIPPED.value]
            assert lines[0]["reason"]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ({"nodes": {"gate": {"params": {"thresh": -33.0}}}}, "skipped"),
            ({"nodes": {"gate": {"params": {"thresh": -48.0}}}}, "meetings"),
            (
                {
                    "global": {"usage_profile": "far_quiet"},
                    "nodes": {"gate": {"params": {"thresh": -33.0}}},
                },
                "far_quiet",
            ),
        ],
    )
    def test_imported_filters_leave_the_setup_in_use(
        self, raw: dict[str, Any], expected: str
    ) -> None:
        """Only a file with other values and no setup of its own does."""
        try:
            document, _report = self.c_Import(raw)
            assert document.m_get_global_settings().m_get_usage_profile().value == expected
        except Exception:
            raise
        finally:
            pass
