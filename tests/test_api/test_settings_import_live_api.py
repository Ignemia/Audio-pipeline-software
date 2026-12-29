"""After an import the live audio, the saved settings and the report say the same."""

from collections.abc import Iterator
from http import HTTPStatus
from pathlib import Path
from typing import Any

import pytest

from src.api import ApiRouteConstants
from src.app.saved_settings_applier import SavedSettingsApplier
from src.audio import IManagedAudioStream
from src.config import (
    NodeSettingsModel,
    SettingsDocumentEditor,
    SettingsImportConstants,
    StateStoreConstants,
)
from src.dsp_core import NodeIds, ServiceResult, StatusCode
from src.dsp_graph import AuditionSelection, GraphEdge
from src.dsp_graph.audition_renderer import AuditionRenderer
from src.dsp_nodes.limiter import LimiterConstants
from tests.support.api_harness import ApiHarness
from tests.support.failing_command_executor import FailingCommandExecutor
from tests.support.scripted_command_executor import ScriptedCommandExecutor
from tests.support.sync_status_probe import SyncStatusProbe

SMOOTH_LIMITER = {
    "reactionMode": "smooth",
    "release": LimiterConstants.SMOOTH_RELEASE_MS,
    "lookahead": LimiterConstants.SMOOTH_LOOKAHEAD_MS,
    "holdMs": LimiterConstants.SMOOTH_HOLD_MS,
}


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
            h.m_executor.m_inner = ScriptedCommandExecutor(
                h.m_executor.m_inner, refused_calls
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

    def test_a_busy_audio_thread_is_no_reason_for_the_default_chain(self) -> None:
        """A wiring that could not be handed over fails the import; the old one runs on."""
        try:
            h = self.m_harness
            wires = [GraphEdge(NodeIds.INPUT, NodeIds.GATE), GraphEdge(NodeIds.GATE, "output")]
            assert h.m_graph.m_replace_edges(wires).m_is_ok()
            assert h.m_state_store.m_update_document(
                lambda document: SettingsDocumentEditor.s_SetWiring(document, wires)
            ).m_is_ok()
            busy = ScriptedCommandExecutor(h.m_executor.m_inner, {0})
            h.m_executor.m_inner = busy

            code, _reply = h.m_request_json(
                "POST",
                ApiRouteConstants.ROUTE_SETTINGS_IMPORT,
                {
                    "graph": {
                        "active_nodes": ["input", "output"],
                        "edges": [{"source_id": "input", "target_id": "output"}],
                    }
                },
            )

            assert code == HTTPStatus.INTERNAL_SERVER_ERROR
            assert h.m_graph.m_get_edges() == wires
            assert h.m_state_store.m_get_document_snapshot().m_get_edges() == wires
        except Exception:
            raise
        finally:
            pass

    def test_a_saved_wiring_that_cannot_run_is_replaced_in_the_settings_too(self) -> None:
        """At the start the page shows the default chain that plays, not the refused one."""
        try:
            h = self.m_harness
            loop = [GraphEdge(NodeIds.GATE, NodeIds.EQ), GraphEdge(NodeIds.EQ, NodeIds.GATE)]
            document = h.m_state_store.m_get_document_snapshot()
            looped = document.m_with_updates(edges=loop, active_nodes=["input", "output"])
            assert h.m_state_store.m_store_document(looped).m_is_ok()

            assert SavedSettingsApplier(h.m_state_store, h.m_hydrator).m_apply().m_is_ok()

            shown = h.m_state_store.m_get_document_snapshot()
            assert shown.m_get_edges() == h.m_graph.m_get_edges()
            wired = {edge.m_source_id for edge in shown.m_get_edges()}
            assert wired <= set(shown.m_get_active_nodes())
            assert h.m_graph.m_get_active_plan().m_has_complete_path
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("solo", "expected"),
        [
            (["gate"], ("output",)),
            (["gate", "comp"], ("output",)),
            (["gate", "eq"], ("eq",)),
            (["eq"], ("eq",)),
        ],
    )
    def test_the_monitor_leaves_a_node_the_import_removed(
        self, solo: list[str], expected: tuple[str, ...]
    ) -> None:
        """The user hears what the canvas shows: the solo nodes left on it, or the output."""
        try:
            h = self.m_harness
            assert h.m_state_store.m_update_document(
                lambda document: SettingsDocumentEditor.s_SetAudition(
                    document, AuditionSelection.s_FromNodeIds(solo)
                )
            ).m_is_ok()

            code, reply = h.m_request_json(
                "POST",
                ApiRouteConstants.ROUTE_SETTINGS_IMPORT,
                {
                    "graph": {
                        "active_nodes": ["input", "eq", "output"],
                        "edges": [
                            {"source_id": "input", "target_id": "eq"},
                            {"source_id": "eq", "target_id": "output"},
                        ],
                    }
                },
            )

            assert code == HTTPStatus.OK
            assert h.m_pipeline.m_get_audition_selection().m_selected_ids == expected
            shown = reply["data"]["settings"]["graph"]["audition"]
            assert tuple(shown["selected_node_ids"]) == expected
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("part", ["microphone name", "solo", "copies", "speakers"])
    def test_a_part_that_answers_with_a_failure_is_named(
        self, part: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The start and an import list every step that did not work, not only broken calls."""
        try:
            h = self.m_harness
            refusal = ServiceResult.s_Err("refused", data=False)
            node = h.m_graph.m_get_node(NodeIds.INPUT).m_get_data()
            target, method, answer, expected = {
                "microphone name": (
                    node, "m_set_parameter", refusal,
                    StateStoreConstants.MSG_NODE_PARAMS_NOT_APPLIED,
                ),
                "solo": (
                    AuditionRenderer, "m_set_selection", refusal,
                    StateStoreConstants.MSG_AUDITION_NOT_APPLIED,
                ),
                "copies": (
                    h.m_pipeline.m_get_shadow_pool(), "m_reset_all", False,
                    StateStoreConstants.MSG_SOLO_NOT_RESET,
                ),
                "speakers": (
                    h.m_engine, "m_set_loopback_target", refusal,
                    StateStoreConstants.MSG_SPEAKER_CAPTURE,
                ),
            }[part]  # fmt: skip
            monkeypatch.setattr(target, method, lambda *_args: answer)
            chain = [NodeIds.INPUT, NodeIds.AEC, NodeIds.OUTPUT]
            document = h.m_state_store.m_get_document_snapshot().m_with_updates(
                active_nodes=chain, edges=GraphEdge.s_Chain(chain)
            )

            result = h.m_hydrator.m_hydrate_runtime(document)

            data = result.m_get_data()
            assert data is not None
            warnings = data["warnings"]
            assert isinstance(warnings, list)
            assert any(str(line).startswith(expected) for line in warnings)
            assert result.m_is_err() is (part in ("microphone name", "solo"))
        except Exception:
            raise
        finally:
            pass

    def test_the_report_names_what_is_not_live_as_the_file_says(self) -> None:
        """A saved microphone that is not there is a note of the report the page shows."""
        try:
            changed = self.m_harness.m_state_store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeGlobal(
                    document, {"input_device_name": "Microphone that was unplugged"}
                )
            )
            assert changed.m_is_ok()
            code, reply = self.m_harness.m_request_json(
                "POST",
                ApiRouteConstants.ROUTE_SETTINGS_IMPORT,
                {"nodes": {"gate": {"params": {"thresh": -31.0}}}},
            )
            assert code == HTTPStatus.OK
            missing = StateStoreConstants.MSG_SAVED_MIC_MISSING_PREFIX
            notes = reply["data"]["report"]["notes"]
            assert [note for note in notes if note.startswith(missing)]
        except Exception:
            raise
        finally:
            pass

    def test_a_buffer_the_engine_cannot_open_refuses_the_import(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The old buffer size runs on, so the file with another one is not called imported."""
        try:
            h = self.m_harness
            assert h.m_engine.m_start().m_is_ok()
            open_stream = h.m_stream_factory.m_open_input_stream

            def Refuse_New_Buffer(
                device_index: int | None, sample_rate: int, block_size: int, callback: Any
            ) -> ServiceResult[IManagedAudioStream]:
                """Fail for the buffer size of the file only."""
                try:
                    if block_size == 256:
                        return ServiceResult.s_Err("Simulated mic open error", StatusCode.ERROR)
                    return open_stream(device_index, sample_rate, block_size, callback)
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(h.m_stream_factory, "m_open_input_stream", Refuse_New_Buffer)
            before = h.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)[1]["data"]

            code, reply = h.m_request_json(
                "POST",
                ApiRouteConstants.ROUTE_SETTINGS_IMPORT,
                {
                    "global": {"buffer_size": 256},
                    "nodes": {"gate": {"params": {"thresh": -31.0}}},
                },
            )

            assert code == HTTPStatus.INTERNAL_SERVER_ERROR
            assert "Simulated mic open error" in reply["data"]["report"]["entries"][-1]["reason"]
            assert h.m_engine.m_is_running()
            after = h.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)[1]["data"]
            assert after["settings"] == before["settings"]
            gate = h.m_graph.m_get_node(NodeIds.GATE).m_get_data()
            assert gate is not None
            saved_params = before["settings"]["nodes"]["gate"]["params"]
            assert gate.m_get_all_parameters()["thresh"] == saved_params["thresh"]
        except Exception:
            raise
        finally:
            pass

    def test_an_engine_that_already_differs_does_not_stop_other_settings(self) -> None:
        """A file that keeps the microphone of the settings is imported all the same."""
        try:
            h = self.m_harness
            assert h.m_engine.m_start().m_is_ok()
            changed = h.m_state_store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeGlobal(
                    document, {"input_device_name": "Scarlett 2i2 Duplex"}
                )
            )
            assert changed.m_is_ok()
            h.m_stream_factory.m_fail_device_indices = {4}

            code, reply = h.m_request_json(
                "POST",
                ApiRouteConstants.ROUTE_SETTINGS_IMPORT,
                {"nodes": {"gate": {"params": {"thresh": -31.0}}}},
            )

            assert code == HTTPStatus.OK
            assert reply["data"]["hydration"]["engine_applied"] is False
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
            h.m_executor.m_inner = FailingCommandExecutor("must not be asked", False)
            saves = SyncStatusProbe.s_SaveCount(h.m_state_store.m_get_sync_status())

            code, reply = h.m_request_json(
                "POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, settings_file
            )

            assert code == HTTPStatus.BAD_REQUEST
            assert reply["message"] == SettingsImportConstants.MSG_IMPORT_EMPTY
            assert SettingsImportConstants.MSG_IMPORT_EMPTY in reply["data"]["report"]["notes"]
            assert reply["data"]["live_applied"] is False
            assert SyncStatusProbe.s_SaveCount(h.m_state_store.m_get_sync_status()) == saves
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
            (NodeIds.LIMITER, {"reactionMode": "smooth"}, SMOOTH_LIMITER),
            (
                NodeIds.LIMITER,
                {"reactionMode": "smooth", "release": 77.0},
                {**SMOOTH_LIMITER, "release": 77.0},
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

    @pytest.mark.parametrize(
        ("node_id", "written"),
        [
            (NodeIds.SPEECH_GATE, {"hangoverMs": 900.0, "preset": "conversation"}),
            (NodeIds.SPEECH_GATE, {"onThresh": 0.4, "sensitivity": 80.0}),
            (NodeIds.DENOISE, {"limit": 40.0, "preset": "strong"}),
            (NodeIds.LIMITER, {"release": 77.0, "reactionMode": "smooth"}),
        ],
    )
    def test_at_the_start_a_preset_replaces_no_value_of_the_file(
        self, node_id: str, written: dict[str, object]
    ) -> None:
        """Whoever writes the file by hand may name the preset after the value."""
        try:
            h = self.m_harness
            document = h.m_state_store.m_get_document_snapshot()
            nodes = document.m_get_nodes()
            others = {k: v for k, v in nodes[node_id].m_get_params().items() if k not in written}
            nodes[node_id] = NodeSettingsModel(node_id=node_id, params={**others, **written})
            assert h.m_state_store.m_store_document(document.m_with_updates(nodes=nodes)).m_is_ok()

            assert SavedSettingsApplier(h.m_state_store, h.m_hydrator).m_apply().m_is_ok()

            live_node = h.m_graph.m_get_node(node_id).m_get_data()
            assert live_node is not None
            named = next(iter(written))
            assert live_node.m_get_all_parameters()[named] == written[named]
        except Exception:
            raise
        finally:
            pass

    def test_a_preset_named_again_is_saved_as_it_is_live_and_stays_so(self) -> None:
        """Neither an import for another node nor the next start changes the speech gate again."""
        try:
            h = self.m_harness
            gate_id, key = NodeIds.SPEECH_GATE, "hangoverMs"
            assert h.m_state_store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeNode(
                    document, gate_id, params={"preset": "conversation", key: 900.0}
                )
            ).m_is_ok()
            assert SavedSettingsApplier(h.m_state_store, h.m_hydrator).m_apply().m_is_ok()
            live_node = h.m_graph.m_get_node(gate_id).m_get_data()
            assert live_node is not None

            seen: list[object] = []
            for node_id, named in (
                (gate_id, {"preset": "conversation"}),
                (NodeIds.GATE, {"thresh": -31.0}),
            ):
                code, reply = h.m_request_json(
                    "POST",
                    ApiRouteConstants.ROUTE_SETTINGS_IMPORT,
                    {"nodes": {node_id: {"params": named}}},
                )
                assert code == HTTPStatus.OK
                seen.append(reply["data"]["settings"]["nodes"][gate_id]["params"][key])
                seen.append(live_node.m_get_all_parameters()[key])
            assert SavedSettingsApplier(h.m_state_store, h.m_hydrator).m_apply().m_is_ok()
            seen.append(live_node.m_get_all_parameters()[key])

            assert seen == [300.0] * 5
        except Exception:
            raise
        finally:
            pass
