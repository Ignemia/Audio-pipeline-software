"""After an import the live audio, the saved settings and the report say the same."""

from collections.abc import Iterator
from http import HTTPStatus
from pathlib import Path

import pytest

from src.api import ApiRouteConstants
from src.config import SettingsImportConstants, StateStoreConstants
from src.dsp_core import NodeIds
from tests.support.api_harness import ApiHarness
from tests.support.failing_command_executor import FailingCommandExecutor
from tests.support.scripted_command_executor import ScriptedCommandExecutor


class TestSettingsImportLiveApi:
    """Imports over HTTP into a running app."""

    @pytest.fixture(autouse=True)
    def m_serve(self, tmp_path: Path) -> Iterator[bool]:
        """One server per test, on the default settings."""
        started = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            self.m_harness: ApiHarness = started
            yield True
        except Exception:
            raise
        finally:
            started.m_shutdown()

    @pytest.mark.parametrize("can_go_back", [True, False])
    def test_a_half_applied_import_is_taken_back(self, can_go_back: bool) -> None:
        """The wiring was live when the nodes failed; the sound is that of the saved settings."""
        try:
            h = self.m_harness
            wires = h.m_graph.m_get_edges()
            refused_calls = {1} if can_go_back else range(1, 100)
            h.m_hydrator.m_executor = ScriptedCommandExecutor(
                h.m_hydrator.m_executor, refused_calls
            )

            code, reply = h.m_request_json(
                "POST",
                ApiRouteConstants.ROUTE_SETTINGS_IMPORT,
                {
                    "nodes": {"gate": {"params": {"thresh": -31.0}}},
                    "graph": {
                        "active_nodes": ["input", "output"],
                        "edges": [{"source_id": "input", "target_id": "output"}],
                    },
                },
            )

            assert code == HTTPStatus.INTERNAL_SERVER_ERROR
            assert reply["message"] == SettingsImportConstants.MSG_LIVE_REJECTED
            assert (h.m_graph.m_get_edges() == wires) is can_go_back
            reason = reply["data"]["report"]["entries"][-1]["reason"]
            assert (StateStoreConstants.MSG_NOT_PUT_BACK in reason) is not can_go_back
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "settings_file",
        [{}, {"nodes": {"gate": {"params": {"thresh": "loud"}}}}, {"window": {"width": 900}}],
    )
    def test_a_file_without_a_usable_value_never_touches_the_audio(
        self, settings_file: dict[str, object]
    ) -> None:
        """The answer is an error with the report; no node is reset and nothing is saved."""
        try:
            h = self.m_harness
            h.m_hydrator.m_executor = FailingCommandExecutor("must not be asked", False)
            saves = h.m_state_store.m_get_sync_status().m_get_save_count()

            code, reply = h.m_request_json(
                "POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, settings_file
            )

            assert code == HTTPStatus.BAD_REQUEST
            assert reply["message"] == SettingsImportConstants.MSG_IMPORT_EMPTY
            assert SettingsImportConstants.MSG_IMPORT_EMPTY in reply["data"]["report"]["notes"]
            assert reply["data"]["live_applied"] is False
            assert h.m_state_store.m_get_sync_status().m_get_save_count() == saves
        except Exception:
            raise
        finally:
            pass

    def test_a_file_with_only_a_wiring_is_imported(self) -> None:
        """The report lists the nodes and the wires as applied."""
        try:
            wires = [{"source_id": "input", "target_id": "output"}]
            code, reply = self.m_harness.m_request_json(
                "POST",
                ApiRouteConstants.ROUTE_SETTINGS_IMPORT,
                {"graph": {"active_nodes": ["input", "output"], "edges": wires}},
            )
            assert code == HTTPStatus.OK
            assert reply["data"]["report"]["summary"]["applied"] == 2
            assert len(reply["data"]["settings"]["graph"]["edges"]) == 1
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("node_id", "named", "expected"),
        [
            (NodeIds.DENOISE, {"limit": 40.0}, {"limit": 40.0, "preset": "custom"}),
            (NodeIds.DENOISE, {"preset": "strong"}, {"limit": 42.0, "preset": "strong"}),
            (
                NodeIds.SPEECH_GATE,
                {"preset": "whisper_sensitive"},
                {"preset": "whisper_sensitive", "onThresh": 0.35, "offThresh": 0.22},
            ),
            (
                NodeIds.SPEECH_GATE,
                {"sensitivity": 80.0},
                {"preset": "custom", "sensitivity": 80.0, "onThresh": 0.32, "offThresh": 0.17},
            ),
        ],
    )
    def test_a_named_value_wins_over_the_current_ones_linked_to_it(
        self, node_id: str, named: dict[str, object], expected: dict[str, object]
    ) -> None:
        """The node and the settings file hold the value of the file and what follows from it."""
        try:
            code, reply = self.m_harness.m_request_json(
                "POST",
                ApiRouteConstants.ROUTE_SETTINGS_IMPORT,
                {"nodes": {node_id: {"params": named}}},
            )
            assert code == HTTPStatus.OK
            saved = reply["data"]["settings"]["nodes"][node_id]["params"]
            live_node = self.m_harness.m_graph.m_get_node(node_id).m_get_data()
            assert live_node is not None
            live = live_node.m_get_all_parameters()
            assert {key: saved[key] for key in expected} == expected
            assert {key: live[key] for key in saved} == saved
        except Exception:
            raise
        finally:
            pass
