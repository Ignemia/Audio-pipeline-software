"""M14 task 14-002: the rules of own and hidden equalizer presets (EP-R4 to EP-R6)."""

import re
from pathlib import Path
from typing import Any

import pytest

from src.config import EqPresetLibraryConstants as Rules
from src.dsp_core import ServiceResult, StatusCode
from tests.support.eq_preset_library_rig import EqPresetLibraryRig as Rig


class TestEqPresetLibrary:
    """Saving, renaming, hiding and deleting through the service."""

    def test_saved_preset_is_listed_and_survives_a_restart(self, tmp_path: Path) -> None:
        """EP-R4: the name is trimmed, the curve kept, and a new start reads both back."""
        try:
            rig = Rig(tmp_path)
            preset_id = rig.m_save("  My Voice  ")
            assert re.fullmatch(Rules.OWN_ID_PATTERN, preset_id)
            assert rig.m_service.m_update("radio", {"hidden": True}).m_is_ok()
            assert rig.m_service.m_update(preset_id, {"hidden": True}).m_is_ok()
            again = Rig(tmp_path)
            assert again.m_library()["own"] == [
                {"id": preset_id, "title": "My Voice", "hidden": True, "curve": Rig.s_Curve()}
            ]
            assert again.m_hidden() == ["radio", preset_id]
            assert again.m_store.m_get_sync_status().m_to_dict()["warnings"] == []
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("title", "message"),
        [
            ("", Rules.MSG_TITLE_LENGTH),
            ("   ", Rules.MSG_TITLE_LENGTH),
            ("x" * 41, Rules.MSG_TITLE_LENGTH),
            (7, Rules.MSG_TITLE_TEXT),
            (None, Rules.MSG_TITLE_TEXT),
            ("two\nlines", Rules.MSG_TITLE_CHARS),
            ("bad \ud800", Rules.MSG_TITLE_CHARS),
            ("MINE", Rules.MSG_TITLE_TAKEN),
            ("radio host", Rules.MSG_TITLE_TAKEN),
            ("Flat", Rules.MSG_TITLE_TAKEN),
            (" custom ", Rules.MSG_TITLE_TAKEN),
        ],
    )
    def test_refused_names(self, tmp_path: Path, title: object, message: str) -> None:
        """EP-R5: 1 to 40 characters and unique, ignoring case; nothing is written."""
        try:
            rig = Rig(tmp_path)
            rig.m_save("Mine")
            before = rig.m_file()
            result = rig.m_service.m_save(title, Rig.s_Curve())
            assert result.m_get_message() == message
            assert result.m_get_code() == StatusCode.INVALID_PARAMETER
            assert rig.m_file() == before
        except Exception:
            raise
        finally:
            pass

    def test_longest_name_is_accepted(self, tmp_path: Path) -> None:
        """Exactly 40 characters is still a name."""
        try:
            rig = Rig(tmp_path)
            rig.m_save("x" * 40)
            assert rig.m_titles() == ["x" * 40]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "change",
        [
            {"gains": [19.0, 0.0, 0.0]},
            {"gains": [0.0, 0.0]},
            {"gains": "loud"},
            {"frequencies": [100.0, 102.0, 5000.0]},
            {"frequencies": [10.0, 1000.0, 5000.0]},
            {"bandCount": 4},
            {"curveType": "zigzag"},
            {"slopeManual": [0, 2, 0]},
            {"outGain": 1.0},
        ],
    )
    def test_refused_curves(self, tmp_path: Path, change: dict[str, object]) -> None:
        """A curve the eq node would refuse is not saved."""
        try:
            rig = Rig(tmp_path)
            result = rig.m_service.m_save("Bad", {**Rig.s_Curve(), **change})
            assert result.m_get_code() == StatusCode.INVALID_PARAMETER
            assert rig.m_titles() == []
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("key", Rules.CURVE_KEYS)
    def test_a_curve_needs_every_key(self, tmp_path: Path, key: str) -> None:
        """Nothing is filled in silently."""
        try:
            rig = Rig(tmp_path)
            curve = Rig.s_Curve()
            del curve[key]
            assert rig.m_service.m_save("Short", curve).m_get_message() == Rules.MSG_CURVE_KEYS
        except Exception:
            raise
        finally:
            pass

    def test_at_most_fifty_own_presets(self, tmp_path: Path) -> None:
        """EP-R5: the 51st is refused; after a delete there is room again."""
        try:
            rig = Rig(tmp_path)
            ids = [rig.m_save(f"Preset {number}") for number in range(50)]
            full = rig.m_service.m_save("One more", Rig.s_Curve())
            assert full.m_get_message() == Rules.MSG_LIMIT
            assert len(rig.m_titles()) == 50
            assert rig.m_service.m_update(ids[0], {"title": "Renamed when full"}).m_is_ok()
            assert rig.m_service.m_delete(ids[1]).m_is_ok()
            rig.m_save("One more")
            assert len(Rig(tmp_path).m_titles()) == 50
        except Exception:
            raise
        finally:
            pass

    def test_rename(self, tmp_path: Path) -> None:
        """Own presets only; its own name in another case is allowed."""
        try:
            rig = Rig(tmp_path)
            first = rig.m_save("First")
            rig.m_save("Second")
            assert rig.m_service.m_update(first, {"title": "FIRST"}).m_is_ok()
            taken = rig.m_service.m_update(first, {"title": "second"})
            assert taken.m_get_message() == Rules.MSG_TITLE_TAKEN
            builtin = rig.m_service.m_update("radio", {"title": "Mine"})
            assert builtin.m_get_message() == Rules.MSG_RENAME_BUILTIN
            unknown = rig.m_service.m_update("p-missing", {"title": "Mine"})
            assert unknown.m_get_message() == Rules.MSG_UNKNOWN_ID
            assert rig.m_titles() == ["FIRST", "Second"]
        except Exception:
            raise
        finally:
            pass

    def test_hide_and_show(self, tmp_path: Path) -> None:
        """EP-R6: every preset except Flat can be hidden and brought back."""
        try:
            rig = Rig(tmp_path)
            own = rig.m_save("Mine")
            for preset_id in ("walkie", "asmr", "walkie", own):
                assert rig.m_service.m_update(preset_id, {"hidden": True}).m_is_ok()
            assert rig.m_hidden() == ["asmr", "walkie", own]
            flat = rig.m_service.m_update("flat", {"hidden": True})
            assert flat.m_get_message() == Rules.MSG_FLAT_VISIBLE
            assert rig.m_service.m_update("flat", {"hidden": False}).m_is_ok()
            assert rig.m_service.m_update("asmr", {"hidden": False}).m_is_ok()
            assert rig.m_service.m_update(own, {"hidden": False}).m_is_ok()
            assert rig.m_hidden() == ["walkie"]
            assert rig.m_service.m_update("asmr", {"hidden": "yes"}).m_is_err()
            unknown = rig.m_service.m_update("nope", {"hidden": True})
            assert unknown.m_get_message() == Rules.MSG_UNKNOWN_ID
        except Exception:
            raise
        finally:
            pass

    def test_title_and_hidden_change_together_or_not_at_all(self, tmp_path: Path) -> None:
        """A refused name leaves the hidden flag alone."""
        try:
            rig = Rig(tmp_path)
            own = rig.m_save("Mine")
            refused = rig.m_service.m_update(own, {"title": "Balanced", "hidden": True})
            assert refused.m_is_err() and rig.m_hidden() == []
            assert rig.m_service.m_update(own, {"title": "Ours", "hidden": True}).m_is_ok()
            assert rig.m_titles() == ["Ours"] and rig.m_hidden() == [own]
            unusable: tuple[dict[str, object], ...] = ({}, {"curve": 1}, {"title": None})
            for changes in unusable:
                assert rig.m_service.m_update(own, changes).m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_hiding_or_deleting_the_active_preset_keeps_the_sound(self, tmp_path: Path) -> None:
        """EP-R6: the curve stays; only a deleted preset stops being the active one."""
        try:
            rig = Rig(tmp_path)
            own = rig.m_save("Mine")
            rig.m_set_equalizer(f"own:{own}")
            assert rig.m_service.m_update(own, {"hidden": True}).m_is_ok()
            assert rig.m_equalizer().m_get_active_preset() == f"own:{own}"
            params = rig.m_equalizer().m_get_params()
            assert rig.m_service.m_delete(own).m_is_ok()
            assert rig.m_equalizer().m_get_active_preset() is None
            assert rig.m_equalizer().m_get_params() == params
            rig.m_set_equalizer("radio:low")
            other = rig.m_save("Other")
            assert rig.m_service.m_delete(other).m_is_ok()
            assert rig.m_equalizer().m_get_active_preset() == "radio:low"
        except Exception:
            raise
        finally:
            pass

    def test_only_own_presets_can_be_deleted(self, tmp_path: Path) -> None:
        """Built-ins stay; an unknown id is reported as not found."""
        try:
            rig = Rig(tmp_path)
            assert rig.m_service.m_delete("radio").m_get_message() == Rules.MSG_DELETE_BUILTIN
            assert rig.m_service.m_delete("p-missing").m_get_message() == Rules.MSG_UNKNOWN_ID
        except Exception:
            raise
        finally:
            pass

    def test_a_change_that_cannot_be_saved_is_dropped(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A full disk must not leave a preset that only looks saved."""
        try:
            rig = Rig(tmp_path)
            rig.m_save("Kept")

            def refuse(_document: Any) -> ServiceResult[Path]:
                """Stand in for a disk that cannot be written."""
                try:
                    return ServiceResult.s_Err("disk full", StatusCode.ERROR)
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(rig.m_repo, "m_save", refuse)
            result = rig.m_service.m_save("Lost", Rig.s_Curve())
            assert result.m_get_message() == "disk full"
            assert rig.m_titles() == ["Kept"]
        except Exception:
            raise
        finally:
            pass
