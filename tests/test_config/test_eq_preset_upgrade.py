"""M14 task 14-002: the upgrade to settings schema 8."""

import json
from pathlib import Path
from typing import Any

import pytest

from src.common import NodeIdNormalizer
from src.config import (
    DefaultSettingsFactory,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    SettingsSchemaMigrator,
    StorageConstants,
    UserSettingsDocument,
)
from tests.support.eq_preset_library_rig import EqPresetLibraryRig as Rig
from tests.support.loader_probe import LoaderProbe

SECTION = SettingsJsonKeys.EQ_PRESETS


class TestSchema8Upgrade:
    """A chosen old preset name becomes Custom; no curve changes."""

    @staticmethod
    def c_Old(active_preset: object, gains: list[float], **params: object) -> Any:
        """A schema 7 document whose equalizer shows active_preset."""
        try:
            document: Any = DefaultSettingsFactory.s_CreateDefaultDocument().m_to_dict()
            document[SettingsJsonKeys.SCHEMA_VERSION] = SettingsSchemaConstants.SCHEMA_V7
            del document[SECTION]
            equalizer = document[SettingsJsonKeys.NODES]["eq"]
            equalizer[SettingsJsonKeys.ACTIVE_PRESET] = active_preset
            equalizer[SettingsJsonKeys.PARAMS].update({"gains": list(gains), **params})
            document[SettingsJsonKeys.NODES]["gate"][SettingsJsonKeys.ACTIVE_PRESET] = "close"
            return document
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Upgraded(document: Any) -> Any:
        """The nodes after the upgrade."""
        try:
            result = SettingsSchemaMigrator.s_Migrate(document)
            data: Any = result.m_get_data()
            assert result.m_is_ok()
            version = data[SettingsJsonKeys.SCHEMA_VERSION]
            assert version == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            assert SECTION not in data  # an import of an old file must not unhide anything
            return data[SettingsJsonKeys.NODES]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "old", ["close", "far", "broadcast", "clarity", "bright", "warm", "flat", "radio:low"]
    )
    def test_old_names_become_custom(self, old: str) -> None:
        """The curve stays exactly as saved; other nodes keep their preset."""
        try:
            gains = [float(n) for n in range(10)]
            nodes = self.c_Upgraded(self.c_Old(old, gains))
            assert nodes["eq"][SettingsJsonKeys.ACTIVE_PRESET] is None
            assert nodes["eq"][SettingsJsonKeys.PARAMS]["gains"] == gains
            assert nodes["gate"][SettingsJsonKeys.ACTIVE_PRESET] == "close"
        except Exception:
            raise
        finally:
            pass

    def test_flat_stays_flat(self) -> None:
        """The one name that still means the same curve."""
        try:
            nodes = self.c_Upgraded(self.c_Old("flat", [0.0] * 10))
            assert nodes["eq"][SettingsJsonKeys.ACTIVE_PRESET] == "flat"
        except Exception:
            raise
        finally:
            pass

    def test_the_older_spelling_inside_params_is_dropped_too(self) -> None:
        """ "_activePreset" would otherwise bring the old name back while loading."""
        try:
            raw = self.c_Old(None, [1.0] * 10, _activePreset="warm")
            document = UserSettingsDocument.s_FromDict(
                SettingsSchemaMigrator.s_Migrate(raw).m_get_data()
            ).m_get_data()
            assert document is not None
            assert document.m_get_nodes()["eq"].m_get_active_preset() is None
        except Exception:
            raise
        finally:
            pass

    def test_a_saved_old_file_loads_as_schema_8(self, tmp_path: Path) -> None:
        """Start-up upgrades the file on disk."""
        try:
            path = tmp_path / StorageConstants.SETTINGS_FILENAME
            path.write_text(json.dumps(self.c_Old("far", [2.0] * 10)), encoding="utf-8")
            rig = Rig(tmp_path)
            assert rig.m_equalizer().m_get_active_preset() is None
            assert rig.m_equalizer().m_get_params()["gains"] == [2.0] * 10
            version = rig.m_file()[SettingsJsonKeys.SCHEMA_VERSION]
            assert version == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            assert rig.m_file()[SECTION] == {"own": [], "hidden": []}
        except Exception:
            raise
        finally:
            pass

    def test_importing_an_old_export_clears_the_current_name(self, tmp_path: Path) -> None:
        """The tolerant loader upgrades first; hidden presets here stay hidden."""
        try:
            rig = Rig(tmp_path)
            rig.m_set_equalizer("boost")
            assert rig.m_service.m_update("asmr", {"hidden": True}).m_is_ok()
            probe = LoaderProbe(
                rig.m_store.m_get_document_snapshot(), self.c_Old("bright", [3.0] * 10)
            )
            merged = probe.m_get_document()
            assert merged is not None
            assert merged.m_get_nodes()["eq"].m_get_active_preset() is None
            assert merged.m_get_eq_presets().m_get_hidden_builtins() == ("asmr",)
        except Exception:
            raise
        finally:
            pass

    def test_failed_migration_step_is_not_stamped_as_current_version(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """s_Migrate returns an error when any upgrade step returns False."""
        try:
            monkeypatch.setattr(
                SettingsSchemaMigrator,
                "c_UpgradeV7ToV8",
                classmethod(lambda _cls, _upgraded: False),
            )
            result = SettingsSchemaMigrator.s_Migrate({"schema_version": 7, "nodes": {}})
            assert result.m_is_err()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("version", [2, 3, 4, 5, 6, 7])
    def test_a_step_that_breaks_off_refuses_the_upgrade(
        self, version: int, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A half upgraded document must not get the new version number: no step would run again."""
        try:
            document = DefaultSettingsFactory.s_CreateDefaultDocument().m_to_dict()
            document[SettingsJsonKeys.SCHEMA_VERSION] = version
            document.pop(SettingsJsonKeys.GRAPH)  # its helper always reported failures

            def Run_Out_Of_Memory(_raw_id: str) -> str:
                """Fail in the middle of a step."""
                raise MemoryError("no room")

            monkeypatch.setattr(NodeIdNormalizer, "s_Normalize", Run_Out_Of_Memory)
            result = SettingsSchemaMigrator.s_Migrate(document)
            assert result.m_get_message() == SettingsSchemaConstants.MSG_MIGRATION_FAILED
        except Exception:
            raise
        finally:
            pass

    def test_empty_gains_list_is_not_kept_as_flat_preset_on_v7_upgrade(self) -> None:
        """An empty gains list does not satisfy 'all gains are zero' for keeping flat."""
        try:
            raw = self.c_Old("flat", [])
            migrated: Any = SettingsSchemaMigrator.s_Migrate(raw).m_get_data()
            assert migrated is not None
            assert migrated["nodes"]["eq"]["active_preset"] is None
        except Exception:
            raise
        finally:
            pass
