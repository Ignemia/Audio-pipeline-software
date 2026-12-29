"""What the page is told when a change cannot be written to the settings file."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from src.api import ControllerConstants
from src.config import SettingsImportConstants
from src.config.import_report_paths import ImportReportPaths
from tests.support.api_harness import ApiHarness
from tests.support.refusing_settings_repository import RefusingSettingsRepository

GATE_CHAIN: dict[str, object] = {
    "active_nodes": ["input", "gate", "output"],
    "edges": [
        {"fromNode": "node-input", "toNode": "node-gate", "toPin": "pin-in"},
        {"fromNode": "node-gate", "toNode": "node-output", "toPin": "pin-in"},
    ],
}


class TestUnsavedSettingsApi:
    """A full disk is reported, the old file stays whole, and later changes are saved again."""

    @pytest.fixture(autouse=True)
    def m_serve(self, tmp_path: Path) -> Iterator[bool]:
        """One server per test, with a saved file and no room for another one."""
        started = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert started.m_request_json("POST", "/api/settings/save", {})[0] == 200
            self.m_file: Path = started.m_repo.m_get_settings_path()
            self.m_saved: bytes = self.m_file.read_bytes()
            started.m_repo.m_is_full = True
            self.m_harness: ApiHarness = started
            yield True
        except Exception:
            raise
        finally:
            started.m_shutdown()

    @pytest.mark.parametrize(
        ("method", "path", "body"),
        [
            ("POST", "/api/graph/edges", GATE_CHAIN),
            ("PUT", "/api/nodes/gate", {"params": {"thresh": -31.0}}),
            ("POST", "/api/audition", {"selected_node_ids": ["gate"]}),
            ("PUT", "/api/global", {"app_mode": "adv"}),
        ],
    )
    def test_live_change_that_is_not_saved_stays_with_a_warning(
        self, method: str, path: str, body: dict[str, object]
    ) -> None:
        """The change was accepted and says that it is not saved; with room again it is saved."""
        try:
            h = self.m_harness
            code, reply = h.m_request_json(method, path, body)
            reason = RefusingSettingsRepository.REFUSAL
            assert (code, reply["success"]) == (200, True)
            assert reply["data"]["warning"] == ControllerConstants.WARN_NOT_SAVED.format(reason)
            assert self.m_file.read_bytes() == self.m_saved

            h.m_repo.m_is_full = False
            code, reply = h.m_request_json(method, path, body)
            assert code == 200 and "warning" not in reply["data"]
            assert self.m_file.read_bytes() != self.m_saved
        except Exception:
            raise
        finally:
            pass

    def test_unsaved_echo_canceller_changes_still_switch_the_speaker_capture(self) -> None:
        """The change is live, so the echo canceller needs its reference signal, or no longer."""
        try:
            h = self.m_harness
            h.m_repo.m_is_full = False
            assert h.m_request_json("POST", "/api/graph/edges", GATE_CHAIN)[0] == 200
            assert h.m_engine.m_start().m_is_ok()
            assert h.m_loopback_service.m_is_enabled() is False
            h.m_repo.m_is_full = True

            echo_chain = {
                "edges": [
                    {"source_id": "input", "target_id": "aec"},
                    {"source_id": "aec", "target_id": "output"},
                ]
            }
            assert h.m_request_json("POST", "/api/graph/edges", echo_chain)[0] == 200
            assert h.m_loopback_service.m_is_enabled() is True
            assert h.m_request_json("PUT", "/api/nodes/aec", {"bypassed": True})[0] == 200
            assert h.m_loopback_service.m_is_enabled() is False
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("action", ["save", "reset", "replace"])
    def test_settings_action_that_is_not_saved_is_reported(self, action: str) -> None:
        """Save, reset and a full replacement answer with the reason; the file stays."""
        try:
            h = self.m_harness
            if action == "replace":
                document = h.m_request_json("GET", "/api/settings")[1]["data"]["settings"]
                request: tuple[str, str, object] = ("PUT", "/api/settings", document)
            else:
                request = ("POST", f"/api/settings/{action}", {})
            code, reply = h.m_request_json(*request)
            assert (code, reply["message"]) == (500, RefusingSettingsRepository.REFUSAL)
            assert self.m_file.read_bytes() == self.m_saved
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("method", "path", "body"),
        [
            ("POST", "/api/settings/reset", {}),
            ("PUT", "/api/settings", {"nodes": {}, "graph": {}}),
            ("PUT", "/api/output-routing", {"master_output_device": "CABLE Input"}),
            ("POST", "/api/profiles/apply", {"profile": "skipped"}),
        ],
        ids=["reset", "replace", "routing", "skipped-question"],
    )
    def test_refused_change_is_not_saved_with_the_next_one(
        self, method: str, path: str, body: dict[str, object]
    ) -> None:
        """ "Failed" used to mean "with your next click": the defaults over the settings."""
        try:
            h = self.m_harness
            h.m_repo.m_is_full = False
            mine = {"params": {"thresh": -31.0}}
            assert h.m_request_json("PUT", "/api/nodes/gate", mine)[0] == 200
            before = h.m_state_store.m_get_state_dict()
            h.m_repo.m_is_full = True
            assert h.m_request_json(method, path, body)[0] == 500
            assert h.m_state_store.m_get_state_dict() == before
            live = h.m_request_json("GET", "/api/nodes/gate")[1]["data"]["params"]
            assert live["thresh"] == -31.0
        except Exception:
            raise
        finally:
            pass

    def test_outputs_follow_an_import_that_is_not_saved(self) -> None:
        """Nodes and engine are the imported ones, so master and monitor must be too."""
        try:
            h = self.m_harness
            settings_file = {"global": {"master_output_device": "CABLE Input"}}
            assert h.m_request_json("POST", "/api/settings/import", settings_file)[0] == 500
            routing = h.m_output_routing.m_get_saved()
            assert routing["master_output_device"] == "CABLE Input"
        except Exception:
            raise
        finally:
            pass

    def test_import_that_is_not_saved_says_that_it_is_live(self) -> None:
        """The page can tell "applied but not saved" from "nothing happened"."""
        try:
            h = self.m_harness
            settings_file = {"nodes": {"gate": {"params": {"thresh": -31.0}}}}
            code, reply = h.m_request_json("POST", "/api/settings/import", settings_file)
            assert code == 500
            assert reply["message"] == SettingsImportConstants.MSG_PERSIST_FAILED
            refused = [e for e in reply["data"]["report"]["entries"] if e["action"] == "rejected"]
            assert [(entry["path"], entry["reason"]) for entry in refused] == [
                (ImportReportPaths.PERSIST, RefusingSettingsRepository.REFUSAL)
            ]
            assert reply["data"]["live_applied"] is True
            assert reply["data"]["persisted"] is False
            assert reply["data"]["settings"]["nodes"]["gate"]["params"]["thresh"] == -31.0
            live = h.m_request_json("GET", "/api/nodes/gate")[1]["data"]["params"]
            assert live["thresh"] == -31.0
            assert self.m_file.read_bytes() == self.m_saved
        except Exception:
            raise
        finally:
            pass
