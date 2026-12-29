"""M14 task 14-002: the /api/eq/presets routes on a live loopback server."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from src.config import EqPresetLibraryConstants as Rules
from src.config import RuntimeEnvironmentMode
from tests.support.api_harness import ApiHarness
from tests.support.eq_preset_library_rig import EqPresetLibraryRig as Rig
from tests.support.eq_preset_plan_table import EqPresetPlanTable as Plan

ROUTE = "/api/eq/presets"
FOREIGN = "http://evil.example"


class TestEqPresetApi:
    """The contract the webapp relies on."""

    @pytest.fixture(autouse=True)
    def m_serve(self, tmp_path: Path) -> Iterator[bool]:
        """One server per test."""
        started = ApiHarness(
            tmp_path / "config", tmp_path / "rec", RuntimeEnvironmentMode.FULL_WORKSTATION
        )
        try:
            self.m_harness: ApiHarness = started
            yield True
        except Exception:
            raise
        finally:
            started.m_shutdown()

    @staticmethod
    def c_Save(harness: ApiHarness, title: str) -> tuple[str, Any]:
        """POST a curve; return the new id and the data."""
        try:
            status, reply = harness.m_request_json(
                "POST", ROUTE, {"title": title, "curve": Rig.s_Curve()}
            )
            assert status == 200, reply
            return reply["data"]["saved_id"], reply["data"]
        except Exception:
            raise
        finally:
            pass

    def test_list_holds_the_built_in_presets(self) -> None:
        """Order, titles, the note, the curves and the fifteen frequencies."""
        try:
            harness = self.m_harness
            status, reply = harness.m_request_json("GET", ROUTE)
            data = reply["data"]
            assert status == 200
            assert set(data) == {"frequencies", "presets", "own"}
            assert data["frequencies"] == list(Plan.FREQUENCIES)
            assert data["own"] == []
            assert [p["id"] for p in data["presets"]] == [
                "flat", "radio", "clarity", "asmr", "balanced",
                "boost", "dynamic", "less_nasal", "extreme", "walkie",
            ]  # fmt: skip
            for preset in data["presets"]:
                assert set(preset) == {"id", "title", "note", "hidden", "curves"}
                for pitch, gains in preset["curves"].items():
                    reference = preset["id"]
                    if reference not in Plan.ROWS:
                        reference = f"{reference}:{pitch}"
                    assert gains == Plan.c_Gains(reference)
            curves = {p["id"]: set(p["curves"]) for p in data["presets"]}
            assert curves["radio"] == {"low", "general", "high"}
            assert curves["extreme"] == {"low", "high"}
            assert curves["walkie"] == {"general"}
        except Exception:
            raise
        finally:
            pass

    def test_save_change_delete(self) -> None:
        """Every write returns the whole library."""
        try:
            harness = self.m_harness
            preset_id, data = self.c_Save(harness, "Mine")
            assert data["own"] == [
                {"id": preset_id, "title": "Mine", "hidden": False, "curve": Rig.s_Curve()}
            ]
            assert len(data["presets"]) == 10
            item = f"{ROUTE}/{preset_id}"
            status, reply = harness.m_request_json("PUT", item, {"title": "Ours", "hidden": True})
            assert status == 200
            assert reply["data"]["own"][0]["title"] == "Ours"
            assert reply["data"]["own"][0]["hidden"] is True
            status, reply = harness.m_request_json("PUT", f"{ROUTE}/walkie", {"hidden": True})
            assert status == 200
            assert [p["id"] for p in reply["data"]["presets"] if p["hidden"]] == ["walkie"]
            status, reply = harness.m_request_json("DELETE", item)
            assert status == 200 and reply["data"]["own"] == []
            assert harness.m_request_json("GET", ROUTE)[1]["data"]["own"] == []
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("method", "path", "body", "status", "message"),
        [
            ("POST", ROUTE, {"title": "", "curve": Rig.s_Curve()}, 400, Rules.MSG_TITLE_LENGTH),
            (
                "POST", ROUTE, {"title": "Balanced", "curve": Rig.s_Curve()}, 400,
                Rules.MSG_TITLE_TAKEN,
            ),
            ("POST", ROUTE, {"title": "A"}, 400, Rules.MSG_SAVE_BODY),
            ("POST", ROUTE, {}, 400, Rules.MSG_SAVE_BODY),
            ("POST", ROUTE, {"title": "A", "curve": {}}, 400, Rules.MSG_CURVE_KEYS),
            ("PUT", f"{ROUTE}/flat", {"hidden": True}, 400, Rules.MSG_FLAT_VISIBLE),
            ("PUT", f"{ROUTE}/radio", {"title": "A"}, 400, Rules.MSG_RENAME_BUILTIN),
            ("PUT", f"{ROUTE}/radio", {}, 400, Rules.MSG_NO_CHANGE),
            ("PUT", f"{ROUTE}/p-none", {"hidden": True}, 404, Rules.MSG_UNKNOWN_ID),
            ("DELETE", f"{ROUTE}/radio", None, 400, Rules.MSG_DELETE_BUILTIN),
            ("DELETE", f"{ROUTE}/p-none", None, 404, Rules.MSG_UNKNOWN_ID),
        ],
    )  # fmt: skip
    def test_refusals(
        self,
        method: str,
        path: str,
        body: object,
        status: int,
        message: str,
    ) -> None:
        """Plain English errors, 400 or 404."""
        try:
            harness = self.m_harness
            got, reply = harness.m_request_json(method, path, body)
            assert (got, reply["message"]) == (status, message)
        except Exception:
            raise
        finally:
            pass

    def test_malformed_json_and_wrong_verb(self) -> None:
        """The router's own answers apply."""
        try:
            harness = self.m_harness
            assert harness.m_request_json("POST", ROUTE, b"{nope")[0] == 400
            assert harness.m_request_json("DELETE", ROUTE)[0] == 405
        except Exception:
            raise
        finally:
            pass

    def test_the_fifty_first_preset_is_refused(self) -> None:
        """EP-R5 over HTTP."""
        try:
            harness = self.m_harness
            for number in range(50):
                self.c_Save(harness, f"Preset {number}")
            status, reply = harness.m_request_json(
                "POST", ROUTE, {"title": "More", "curve": Rig.s_Curve()}
            )
            assert (status, reply["message"]) == (400, Rules.MSG_LIMIT)
        except Exception:
            raise
        finally:
            pass

    def test_another_web_page_cannot_write(self) -> None:
        """The Origin guard covers the new write routes."""
        try:
            harness = self.m_harness
            preset_id, _ = self.c_Save(harness, "Mine")
            item = f"{ROUTE}/{preset_id}"
            calls = (
                ("POST", ROUTE, {"title": "Theirs", "curve": Rig.s_Curve()}),
                ("PUT", item, {"title": "Theirs"}),
                ("DELETE", item, None),
            )
            for method, path, body in calls:
                assert harness.m_request_json(method, path, body, origin=FOREIGN)[0] == 403
            own = harness.m_request_json("GET", ROUTE)[1]["data"]["own"]
            assert [p["title"] for p in own] == ["Mine"]
        except Exception:
            raise
        finally:
            pass

    def test_settings_routes_keep_and_check_the_library(self) -> None:
        """A full PUT from a page that does not know the library keeps it, and so does a reset."""
        try:
            harness = self.m_harness
            preset_id, _ = self.c_Save(harness, "Mine")
            document = harness.m_request_json("GET", "/api/settings")[1]["data"]["settings"]
            assert document["eq_presets"]["own"][0]["id"] == preset_id
            del document["eq_presets"]
            status, reply = harness.m_request_json("PUT", "/api/settings", document)
            assert status == 200, reply
            assert harness.m_request_json("GET", ROUTE)[1]["data"]["own"][0]["id"] == preset_id
            document["eq_presets"] = {"own": ["junk"]}
            assert harness.m_request_json("PUT", "/api/settings", document)[0] == 400
            exported = harness.m_request_json("GET", "/api/settings/export")[1]["data"]["document"]
            assert harness.m_request_json("PUT", f"{ROUTE}/walkie", {"hidden": True})[0] == 200
            assert harness.m_request_json("POST", "/api/settings/reset")[0] == 200
            kept = harness.m_request_json("GET", ROUTE)[1]["data"]
            assert [own["id"] for own in kept["own"]] == [preset_id]
            assert [p["id"] for p in kept["presets"] if p["hidden"]] == ["walkie"]
            assert harness.m_request_json("DELETE", f"{ROUTE}/{preset_id}")[0] == 200
            status, reply = harness.m_request_json("POST", "/api/settings/import", exported)
            assert status == 200, reply
            assert harness.m_request_json("GET", ROUTE)[1]["data"]["own"][0]["id"] == preset_id
        except Exception:
            raise
        finally:
            pass

    def test_the_equalizer_keeps_its_preset_reference(self) -> None:
        """active_preset is stored as sent and cleared with null."""
        try:
            harness = self.m_harness
            for reference in ("radio:low", None):
                status, _ = harness.m_request_json(
                    "PUT", "/api/nodes/eq", {"active_preset": reference}
                )
                assert status == 200
                saved = harness.m_request_json("GET", "/api/settings")[1]["data"]["settings"]
                assert saved["nodes"]["eq"]["active_preset"] == reference
        except Exception:
            raise
        finally:
            pass
