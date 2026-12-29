"""A change made while a whole settings document is applied is neither lost nor half done."""

import threading
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from src.app.game_warning_actions import GameWarningActions
from src.config import UserSettingsDocument
from src.dsp_core import ServiceResult
from tests.support.api_harness import ApiHarness
from tests.support.wait_reporting_lock import WaitReportingLock

GATE_CHAIN: dict[str, object] = {
    "active_nodes": ["input", "gate", "output"],
    "edges": [
        {"fromNode": "node-input", "toNode": "node-gate", "toPin": "pin-in"},
        {"fromNode": "node-gate", "toNode": "node-output", "toPin": "pin-in"},
    ],
}
PLACES: dict[str, object] = {"node_positions": {"node-gate": {"x": 123.0, "y": 45.0}}}
IMPORT: tuple[str, str, object] = (
    "POST",
    "/api/settings/import",
    {"nodes": {"gate": {"params": {"hold": 180.0}}}},
)
PROFILE: tuple[str, str, object] = ("POST", "/api/profiles/apply", {"profile": "meetings"})


class TestLostChangesApi:
    """The document changes while it is read into the live nodes; events decide the order."""

    WAIT_S: float = 10.0

    @pytest.fixture(autouse=True)
    def m_serve(self, tmp_path: Path) -> Iterator[bool]:
        """One server per test; the lock of the settings changes tells when somebody waits."""
        started = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            self.m_harness: ApiHarness = started
            self.m_changes: WaitReportingLock = WaitReportingLock()
            vars(started.m_state_store)["_PipelineStateStoreService__m_changes"] = self.m_changes
            yield True
        except Exception:
            raise
        finally:
            started.m_shutdown()

    def m_send(self, method: str, path: str, body: object) -> bool:
        """Send a request that has to succeed."""
        try:
            code, reply = self.m_harness.m_request_json(method, path, body)
            assert code == 200, reply
            return True
        except Exception:
            raise
        finally:
            pass

    def m_change_during(
        self,
        whole: tuple[str, str, object],
        change: Callable[[], bool],
        monkeypatch: pytest.MonkeyPatch,
        is_after_live: bool = True,
    ) -> bool:
        """Start change while whole makes its document live; both end before this returns."""
        try:
            hydrate = self.m_harness.m_hydrator.m_hydrate_runtime
            done: list[bool] = []

            def Change() -> bool:
                """Make the change; when it does not have to wait, say so in the same way."""
                try:
                    done.append(change())
                    return True
                finally:
                    self.m_changes.m_waiting.set()

            worker = threading.Thread(target=Change)

            def Hydrate(
                document: UserSettingsDocument, preserve_monitor: bool = False
            ) -> ServiceResult[dict[str, object]]:
                """Let the change arrive before or after the document is live."""
                try:
                    if not is_after_live:
                        worker.start()
                        assert self.m_changes.m_waiting.wait(self.WAIT_S)
                    result = hydrate(document, preserve_monitor=preserve_monitor)
                    if is_after_live:
                        worker.start()
                        assert self.m_changes.m_waiting.wait(self.WAIT_S)
                    return result
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(self.m_harness.m_hydrator, "m_hydrate_runtime", Hydrate)
            self.m_send(*whole)
            worker.join(self.WAIT_S)
            assert done == [True]
            return True
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("whole", [IMPORT, PROFILE], ids=["import", "profile"])
    def test_a_moved_card_is_kept(
        self, whole: tuple[str, str, object], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The layout has no live copy, so the document is the only place it exists."""
        try:
            self.m_change_during(
                whole, lambda: self.m_send("PUT", "/api/layout", PLACES), monkeypatch
            )
            place = self.m_harness.m_state_store.m_get_document_snapshot().m_get_node_positions()
            assert (place["node-gate"].m_get_x(), place["node-gate"].m_get_y()) == (123.0, 45.0)
        except Exception:
            raise
        finally:
            pass

    def test_the_answer_to_the_game_warning_is_kept(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """ "Don't warn me again" comes from a window of its own, not from a request."""
        try:
            h = self.m_harness
            actions = GameWarningActions(h.m_graph, h.m_state_store)
            assert actions.m_is_warning_enabled()
            self.m_change_during(IMPORT, actions.m_disable_warning, monkeypatch)
            assert not actions.m_is_warning_enabled()
        except Exception:
            raise
        finally:
            pass

    def test_solo_heard_is_solo_saved(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A Solo switched on during an import stays on, live and in the file."""
        try:
            self.m_send("POST", "/api/graph/edges", GATE_CHAIN)
            self.m_change_during(
                IMPORT,
                lambda: self.m_send("POST", "/api/audition", {"selected_node_ids": ["gate"]}),
                monkeypatch,
                is_after_live=False,
            )
            saved = self.m_harness.m_state_store.m_get_document_snapshot().m_get_audition()
            live = self.m_harness.m_pipeline.m_get_audition_selection()
            assert saved.m_selected_ids == live.m_selected_ids == ("gate",)
        except Exception:
            raise
        finally:
            pass

    def test_a_slider_moved_during_a_replacement_is_live_and_saved(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The document used to go over the live value and leave the new one only in the file."""
        try:
            h = self.m_harness
            document = h.m_state_store.m_get_state_dict()
            self.m_change_during(
                ("PUT", "/api/settings", document),
                lambda: self.m_send("PUT", "/api/nodes/gate", {"params": {"thresh": -31.0}}),
                monkeypatch,
                is_after_live=False,
            )
            live = h.m_request_json("GET", "/api/nodes/gate")[1]["data"]["params"]
            saved = h.m_state_store.m_get_document_snapshot().m_get_nodes()["gate"].m_get_params()
            assert (live["thresh"], saved["thresh"]) == (-31.0, -31.0)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("method", "path", "body"),
        [
            ("PUT", "/api/nodes/gate", {"params": {"thresh": -31.0}}),
            ("POST", "/api/graph/edges", GATE_CHAIN),
            ("POST", "/api/audition", {"selected_node_ids": ["output"]}),
            ("PUT", "/api/layout", PLACES),
        ],
    )
    def test_page_goes_on_while_devices_are_scanned(
        self, method: str, path: str, body: dict[str, object]
    ) -> None:
        """These changes never take the write gate, which a lost microphone holds for seconds.

        It is also what rules out a deadlock: the gate always comes before the settings changes.
        """
        try:
            with self.m_harness.m_write_lock:
                self.m_send(method, path, body)
        except Exception:
            raise
        finally:
            pass
