"""M14 task 14-002: presets in export, import and in a damaged settings file."""

import json
from pathlib import Path
from typing import Any

import pytest

from src.config import (
    DefaultSettingsFactory,
    ImportAction,
    SettingsDocumentReader,
    SettingsExportService,
    SettingsJsonKeys,
    StorageConstants,
    UserSettingsDocument,
)
from tests.support.eq_preset_library_rig import EqPresetLibraryRig as Rig
from tests.support.loader_probe import LoaderProbe

SECTION = SettingsJsonKeys.EQ_PRESETS
COPY_NAME = "settings.damaged-presets.json"


class TestEqPresetTransfer:
    """EP-R4: the library travels with the settings and damaged entries are dropped."""

    @staticmethod
    def c_Entry(preset_id: str, title: str, **changes: object) -> dict[str, object]:
        """One saved preset as it appears in a file."""
        try:
            return {"id": preset_id, "title": title, "curve": Rig.s_Curve(), **changes}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Export(rig: Rig) -> Any:
        """The export document of a rig, after a JSON round trip."""
        try:
            built = SettingsExportService().m_build_export_document(
                rig.m_store.m_get_document_snapshot()
            )
            assert built.m_is_ok()
            return json.loads(json.dumps(built.m_get_data()))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Library(document: UserSettingsDocument | None) -> Any:
        """The library section of a document."""
        try:
            assert document is not None
            return document.m_get_eq_presets().m_to_dict()
        except Exception:
            raise
        finally:
            pass

    def test_export_then_import_brings_presets_and_hidden_ones(self, tmp_path: Path) -> None:
        """A second computer gets the same list."""
        try:
            source = Rig(tmp_path / "a")
            own = source.m_save("Mine")
            assert source.m_service.m_update("walkie", {"hidden": True}).m_is_ok()
            assert source.m_service.m_update(own, {"hidden": True}).m_is_ok()
            exported = self.c_Export(source)
            assert SECTION in exported["sections"]
            probe = LoaderProbe(DefaultSettingsFactory.s_CreateDefaultDocument(), exported)
            merged = probe.m_get_document()
            assert self.c_Library(merged) == exported[SECTION]
            assert f"{SECTION}.own[0]" in probe.m_get_paths(ImportAction.APPLIED)
            assert f"{SECTION}.hidden" in probe.m_get_paths(ImportAction.APPLIED)
            assert probe.m_get_paths(ImportAction.REJECTED) == []
            assert SECTION not in probe.m_get_paths(ImportAction.SKIPPED)
        except Exception:
            raise
        finally:
            pass

    def test_import_adds_and_replaces_without_deleting(self, tmp_path: Path) -> None:
        """Same id is replaced, new id added, what the file does not name stays."""
        try:
            rig = Rig(tmp_path)
            kept = rig.m_save("Kept")
            changed = rig.m_save("Changed")
            current = rig.m_store.m_get_document_snapshot()
            payload = {
                SECTION: {
                    "own": [
                        self.c_Entry(changed, "Changed again"),
                        self.c_Entry("p-new", "New"),
                        self.c_Entry("p-clash", "kept"),
                        self.c_Entry("p-bad", "Bad", curve={"bandCount": 3}),
                    ]
                }
            }
            probe = LoaderProbe(current, payload)
            own = self.c_Library(probe.m_get_document())["own"]
            assert [(p["id"], p["title"]) for p in own] == [
                (kept, "Kept"),
                (changed, "Changed again"),
                ("p-new", "New"),
            ]
            assert probe.m_get_paths(ImportAction.REJECTED) == [
                f"{SECTION}.own[2]",
                f"{SECTION}.own[3]",
            ]
        except Exception:
            raise
        finally:
            pass

    def test_a_missing_own_preset_leaves_the_equalizer_on_custom(self) -> None:
        """The graph card would name an own preset that the dialog does not have."""
        try:
            current = DefaultSettingsFactory.s_CreateDefaultDocument()
            entry = {"active_preset": "own:p-gone", "params": Rig.s_Curve()}
            probe = LoaderProbe(current, {"nodes": {"eq": entry}})
            merged = probe.m_get_document()
            assert merged is not None
            assert merged.m_get_nodes()["eq"].m_get_active_preset() != "own:p-gone"
        except Exception:
            raise
        finally:
            pass

    def test_a_dropped_own_preset_leaves_the_equalizer_on_custom_at_the_start(
        self, tmp_path: Path
    ) -> None:
        """The preset cannot be read, so only the curve stays; a readable one keeps its name."""
        try:
            rig = Rig(tmp_path)
            name = f"own:{rig.m_save('Mine')}"
            rig.m_set_equalizer(name)
            again = Rig(tmp_path)
            assert again.m_equalizer().m_get_active_preset() == name

            raw = again.m_file()
            raw[SECTION]["own"][0]["hidden"] = "no"
            again.m_repo.m_get_settings_path().write_text(json.dumps(raw), encoding="utf-8")
            damaged = Rig(tmp_path)

            assert damaged.m_equalizer().m_get_active_preset() is None
            assert damaged.m_equalizer().m_get_params() == again.m_equalizer().m_get_params()
        except Exception:
            raise
        finally:
            pass

    def test_import_stops_at_fifty(self) -> None:
        """A file cannot push the list past the limit."""
        try:
            entries = [self.c_Entry(f"p-{n}", f"Preset {n}") for n in range(52)]
            current = DefaultSettingsFactory.s_CreateDefaultDocument()
            probe = LoaderProbe(current, {SECTION: {"own": entries}})
            assert len(self.c_Library(probe.m_get_document())["own"]) == 50
            assert len(probe.m_get_paths(ImportAction.REJECTED)) == 2
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "payload",
        [{}, {SECTION: "junk"}, {SECTION: {"own": 5, "hidden": "radio"}}],
    )
    def test_import_without_a_usable_section_keeps_the_library(
        self, tmp_path: Path, payload: dict[str, object]
    ) -> None:
        """An older export or a damaged section changes nothing."""
        try:
            rig = Rig(tmp_path)
            rig.m_save("Mine")
            assert rig.m_service.m_update("asmr", {"hidden": True}).m_is_ok()
            current = rig.m_store.m_get_document_snapshot()
            probe = LoaderProbe(current, payload)
            assert self.c_Library(probe.m_get_document()) == self.c_Library(current)
            assert bool(probe.m_get_paths(ImportAction.REJECTED)) == bool(payload)
        except Exception:
            raise
        finally:
            pass

    def test_a_damaged_entry_on_disk_is_dropped_and_named(self, tmp_path: Path) -> None:
        """The file still loads, the good entries stay and a warning tells what was lost."""
        try:
            rig = Rig(tmp_path)
            good = rig.m_save("Good")
            raw = rig.m_file()
            raw[SECTION]["own"] += [
                self.c_Entry("p-loud", "Loud", curve={**Rig.s_Curve(), "gains": [99, 0, 0]}),
                self.c_Entry("Not An Id", "Wrong id"),
                self.c_Entry("radio", "Id of a built-in one"),
                self.c_Entry(good, "Twin id"),
                self.c_Entry("p-twin", "GOOD"),
                self.c_Entry("p-flag", "Flag", hidden="no"),
                "junk",
            ]
            raw[SECTION]["hidden"] = ["walkie", "flat", "gone", 4]
            rig.m_repo.m_get_settings_path().write_text(json.dumps(raw), encoding="utf-8")
            again = Rig(tmp_path)
            assert again.m_titles() == ["Good"]
            assert again.m_hidden() == ["walkie"]
            status: Any = again.m_store.m_get_sync_status().m_to_dict()
            copy_note, *warnings = status["warnings"]
            assert copy_note == StorageConstants.MSG_PRESETS_KEPT.format(name=COPY_NAME)
            assert [w.split(":")[0] for w in warnings] == [
                *(f"{SECTION}.own[{index}]" for index in range(1, 8)),
                *(f"{SECTION}.hidden[{index}]" for index in range(1, 4)),
            ]
            assert list(tmp_path.glob("*.corrupt.*")) == []
            again.m_save("Next")
            assert [own["title"] for own in again.m_file()[SECTION]["own"]] == ["Good", "Next"]
            kept = json.loads((tmp_path / COPY_NAME).read_text(encoding="utf-8"))
            assert kept == raw
        except Exception:
            raise
        finally:
            pass

    def test_a_new_builtin_preset_never_costs_an_own_one(self, tmp_path: Path) -> None:
        """A preset saved before the app used its name stays, under a free name."""
        try:
            rig = Rig(tmp_path)
            rig.m_save("Good")
            raw = rig.m_file()
            raw[SECTION]["own"] += [
                self.c_Entry("p-radio", "Radio Host"),
                self.c_Entry("p-second", "Radio Host (2)"),
                self.c_Entry("p-custom", "custom"),
            ]
            rig.m_repo.m_get_settings_path().write_text(json.dumps(raw), encoding="utf-8")

            again = Rig(tmp_path)

            titles = ["Good", "Radio Host (3)", "Radio Host (2)", "custom (2)"]
            assert again.m_titles() == titles
            status: Any = again.m_store.m_get_sync_status().m_to_dict()
            assert status["warnings"] == []
            again.m_save("Next")
            assert [own["title"] for own in again.m_file()[SECTION]["own"]] == [*titles, "Next"]
            strict = SettingsDocumentReader.s_ReadComplete(raw)
            assert strict.m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_every_damaged_file_is_copied_once(self, tmp_path: Path) -> None:
        """Starting again adds no copy; other damage gets a file of its own."""
        try:
            rig = Rig(tmp_path)
            rig.m_save("Good")
            path = rig.m_repo.m_get_settings_path()
            raw = rig.m_file()
            for damage, copies in (("one", 1), ("one", 1), ("two", 2)):
                raw[SECTION]["own"] = [damage]
                path.write_text(json.dumps(raw), encoding="utf-8")
                Rig(tmp_path)
                assert len(list(tmp_path.glob("settings.damaged-presets*.json"))) == copies
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("section", ["junk", 5, {"own": {}, "hidden": {}}])
    def test_a_damaged_section_never_breaks_the_file(
        self, tmp_path: Path, section: object
    ) -> None:
        """Other settings survive whatever the section holds."""
        try:
            rig = Rig(tmp_path)
            rig.m_set_equalizer("boost")
            raw = rig.m_file()
            raw[SECTION] = section
            rig.m_repo.m_get_settings_path().write_text(json.dumps(raw), encoding="utf-8")
            again = Rig(tmp_path)
            assert again.m_equalizer().m_get_active_preset() == "boost"
            assert again.m_titles() == []
            assert again.m_store.m_get_sync_status().m_to_dict()["warnings"]
            assert SettingsDocumentReader.s_ReadComplete(raw).m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_importing_all_invalid_hidden_presets_keeps_existing_hidden_list(
        self, tmp_path: Path
    ) -> None:
        """An import whose hidden list has only invalid entries must not wipe saved hidden ones."""
        try:
            rig = Rig(tmp_path)
            assert rig.m_service.m_update("walkie", {"hidden": True}).m_is_ok()
            probe = LoaderProbe(
                rig.m_store.m_get_document_snapshot(),
                {SECTION: {"hidden": ["flat", "not-a-preset"]}},
            )
            merged = probe.m_get_document()
            assert merged is not None
            assert merged.m_get_eq_presets().m_get_hidden_builtins() == ("walkie",)
        except Exception:
            raise
        finally:
            pass
