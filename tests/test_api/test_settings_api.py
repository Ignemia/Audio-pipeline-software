"""End-to-end HTTP restart persistence, non-dropout updates, CLI flags, and Launcher tests."""

import json
import socket
import urllib.request
from pathlib import Path

import pytest

from src.api import ApiResponseKeys, EngineControlController, MimeTypeCatalog
from src.api.controller_constants import ControllerConstants
from src.app import (
    AppLaunchOptions,
    ApplicationLauncher,
    CliArgumentParserService,
)
from src.audio import DeviceDiscoveryService, LoopbackReferenceService
from src.config import (
    RuntimeEnvironmentMode,
    SettingsDocumentEditor,
    SettingsJsonKeys,
    SettingsSaving,
)
from src.dsp_core import ServiceResult
from tests.support.api_harness import ApiHarness
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.mock_loopback_factory import MockLoopbackFactory


class TestSettingsPersistenceApi:
    """End-to-end restart persistence, non-dropout updates, reset, error guards, and CLI."""

    def test_http_mutations_persist_across_full_server_restart(self, tmp_path: Path) -> None:
        """Verify HTTP mutations persist across server restart and validate invalid payloads."""
        cfg_dir = tmp_path / "cfg"
        rec_dir = tmp_path / "rec"
        h1 = ApiHarness(cfg_dir, rec_dir, RuntimeEnvironmentMode.FULL_WORKSTATION)
        try:
            code, _ = h1.m_request_json(
                "PUT",
                "/api/global",
                {
                    "app_mode": "adv",
                    "active_overarching": "broadcast_pro",
                    "mic": "Legacy Headset Mic",
                    "buffer": 256,
                },
            )
            assert code == 200

            assert h1.m_request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            open_count_before = h1.m_stream_factory.m_open_count
            code, _ = h1.m_request_json("PUT", "/api/global", {"game_warning": False})
            assert code == 200
            assert h1.m_stream_factory.m_open_count == open_count_before
            assert h1.m_engine.m_is_running() is True

            code, _ = h1.m_request_json(
                "PUT",
                "/api/nodes/hpf",
                {
                    "bypassed": True,
                    "mode": "basic",
                    "active_preset": "heavy_desk",
                    "params": {"cutoff": 110},
                },
            )
            assert code == 200
            code, eq_upd = h1.m_request_json(
                "PUT",
                "/api/nodes/eq",
                {"active_preset": "clarity", "params": {"outGain": 2.0}},
            )
            assert code == 200
            assert "active_preset" not in eq_upd["data"]["params"]
            code, _ = h1.m_request_json("PUT", "/api/nodes/eq", {"active_preset": None})
            assert code == 200

            new_edges = [
                {"fromNode": "node-input", "toNode": "node-gate", "toPin": "pin-in"},
                {"fromNode": "node-gate", "toNode": "node-output", "toPin": "pin-in"},
            ]
            code, _ = h1.m_request_json(
                "POST",
                "/api/graph/edges",
                {"edges": new_edges, "active_nodes": ["input", "gate", "output"]},
            )
            assert code == 200
            code, _ = h1.m_request_json(
                "POST", "/api/audition", {"selected_node_ids": ["gate"]}
            )
            assert code == 200

            code, _ = h1.m_request_json(
                "PUT",
                "/api/layout",
                {
                    "node_positions": {"node-gate": {"x": 420, "y": 190}},
                    "active_nodes": ["input", "gate", "output"],
                    "ui": {"window_width": 1600, "window_height": 900},
                },
            )
            assert code == 200
        except Exception:
            raise
        finally:
            h1.m_shutdown()

        h2 = ApiHarness(cfg_dir, rec_dir, RuntimeEnvironmentMode.FULL_WORKSTATION)
        try:
            code, state = h2.m_request_json("GET", "/api/state")
            assert code == 200
            data = state["data"]
            assert data["engine_config"]["buffer_size"] == 256
            assert data["engine_config"]["input_device_index"] == 2
            assert data["audition"]["selected_node_ids"] == ["gate"]
            graph_sec = data["graph"]
            assert graph_sec["ordered_ids"] == ["input", "gate", "output"]

            code, settings_resp = h2.m_request_json("GET", "/api/settings")
            assert code == 200
            saved = settings_resp["data"][ApiResponseKeys.SETTINGS]
            glob_sec = saved[SettingsJsonKeys.GLOBAL]
            nodes_sec = saved[SettingsJsonKeys.NODES]
            layout_sec = saved[SettingsJsonKeys.LAYOUT]
            ui_sec = saved[SettingsJsonKeys.UI]
            assert glob_sec[SettingsJsonKeys.GAME_WARNING] is False
            assert nodes_sec["hpf"][SettingsJsonKeys.BYPASSED] is True
            hpf_node = nodes_sec["hpf"]
            assert hpf_node[SettingsJsonKeys.ACTIVE_PRESET] == "heavy_desk"
            assert hpf_node[SettingsJsonKeys.PARAMS]["cutoff"] == 110
            assert nodes_sec["eq"][SettingsJsonKeys.ACTIVE_PRESET] is None
            node_positions = layout_sec[SettingsJsonKeys.NODE_POSITIONS]
            gate_pos = node_positions["node-gate"]
            assert gate_pos["x"] == 420.0
            assert ui_sec[SettingsJsonKeys.WINDOW_WIDTH] == 1600

            full_doc = dict(saved)
            full_doc_nodes = dict(full_doc[SettingsJsonKeys.NODES])
            full_doc_nodes["gate"] = {
                "enabled": True,
                "mode": "adv",
                "params": {"thresh": -31.0},
            }
            full_doc[SettingsJsonKeys.NODES] = full_doc_nodes
            code, _ = h2.m_request_json("PUT", "/api/settings", {"settings": full_doc})
            assert code == 200
            gate_node = h2.m_graph.m_get_node("gate").m_get_data()
            assert gate_node is not None and gate_node.m_get_all_parameters()["thresh"] == -31.0

            h2.m_request_json("PUT", "/api/nodes/eq", {"params": {"trim": -5.0}})
            code, save_res = h2.m_request_json("POST", "/api/settings/save", {})
            assert code == 200 and save_res["success"] is True

            code, reset_res = h2.m_request_json("POST", "/api/settings/reset", {})
            assert code == 200
            reset_settings = reset_res["data"][ApiResponseKeys.SETTINGS]
            reset_glob = reset_settings[SettingsJsonKeys.GLOBAL]
            reset_graph = reset_settings[SettingsJsonKeys.GRAPH]
            assert reset_glob[SettingsJsonKeys.BUFFER_SIZE] == 128
            assert len(reset_graph[SettingsJsonKeys.EDGES]) == 9
            eq_live = h2.m_graph.m_get_node("eq").m_get_data()
            assert eq_live is not None and "trim" not in eq_live.m_get_all_parameters()

            assert h2.m_request_json("PUT", "/api/global", {"buffer": 0})[0] == 400
            assert h2.m_request_json("PUT", "/api/global", {"app_mode": "invalid"})[0] == 400
            assert h2.m_request_json("PUT", "/api/global", '{"buffer": NaN}')[0] == 400
            assert h2.m_request_json("PUT", "/api/layout", {})[0] == 400
            bad_ui: dict[str, object] = {"ui": {"window_width": "bad"}}
            assert h2.m_request_json("PUT", "/api/layout", bad_ui)[0] == 400
            wrong_layouts: tuple[tuple[dict[str, object], str], ...] = (
                ({"node_positions": []}, ControllerConstants.MSG_INVALID_POSITIONS),
                ({"active_nodes": "gate"}, ControllerConstants.MSG_INVALID_ACTIVE_NODES),
            )
            for wrong, message in wrong_layouts:
                code, refused = h2.m_request_json("PUT", "/api/layout", wrong)
                assert (code, refused["message"]) == (400, message)
            assert h2.m_request_json("PUT", "/api/settings", {"schema_version": 99})[0] == 400
            assert (
                h2.m_request_json(
                    "PUT",
                    "/api/settings",
                    {
                        "graph": {
                            "edges": [
                                {"source_id": "gate", "target_id": "eq", "target_port": "main"},
                                {"source_id": "eq", "target_id": "gate", "target_port": "main"},
                            ]
                        }
                    },
                )[0]
                == 400
            )
            assert (
                h2.m_request_json(
                    "PUT",
                    "/api/settings",
                    {"graph": {"audition": {"selected_node_ids": ["<img src=x>"]}}},
                )[0]
                == 400
            )
        except Exception:
            raise
        finally:
            h2.m_shutdown()

    def test_cli_flags_and_application_launcher_no_persist(self, tmp_path: Path) -> None:
        """Verify CLI config flags and ApplicationLauncher --no-persist isolation."""
        try:
            cfg_dir = tmp_path / "cli_cfg"
            parsed = CliArgumentParserService.s_ParseArguments(
                ["--config-dir", str(cfg_dir), "--no-persist", "-hl"]
            )
            assert parsed.m_is_ok()
            opts = parsed.m_get_data()
            assert opts is not None
            assert opts.m_config_dir == cfg_dir
            assert opts.m_is_no_persist is True

            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
                probe.bind(("127.0.0.1", 0))
                free_port = int(probe.getsockname()[1])
            loopback = LoopbackReferenceService(factory=MockLoopbackFactory())
            launcher = ApplicationLauncher(
                AppLaunchOptions(
                    m_http_port=free_port,
                    m_http_host="127.0.0.1",
                    m_config_dir=cfg_dir,
                    m_is_no_persist=True,
                ),
                discovery=DeviceDiscoveryService(backend=MockAudioBackendProvider()),
                stream_factory=MockAudioStreamFactory(),
                loopback_service=loopback,
            )
            try:
                assert launcher.m_start().m_is_ok()
                assert loopback.m_is_enabled(), "the echo canceller listens to the mock speakers"
                assert launcher.m_get_audio_engine().m_is_running(), "engine must run from startup"
                state_url = f"http://127.0.0.1:{free_port}/api/state"
                with urllib.request.urlopen(state_url, timeout=10) as reply:
                    state = json.loads(reply.read())
                data = state.get("data", state)
                rows = data["node_delays"]
                assert (rows[0]["node_id"], rows[-1]["node_id"]) == ("input", "output")
                total_ms = sum(row["total_ms"] for row in rows)
                assert data["voice_delay_ms"] == pytest.approx(total_ms, abs=1.0) and total_ms > 0
                window: dict[str, object] = {"window_width": 720, "window_height": 480}
                assert (
                    launcher.m_get_state_store()
                    .m_update_document(
                        lambda document: SettingsDocumentEditor.s_ChangeLayout(document, ui=window),
                        SettingsSaving.SOON,
                    )
                    .m_is_ok()
                )
            finally:
                assert launcher.m_stop().m_is_ok()
            assert (cfg_dir / "settings.json").exists() is False
        except Exception:
            raise
        finally:
            pass

    def test_voice_delay_ms_omitted_when_callback_missing_or_errors(self, tmp_path: Path) -> None:
        """GET /api/state omits voice_delay_ms when the delay callback is None or returns error."""
        harness = ApiHarness(
            tmp_path / "cfg", tmp_path / "rec", RuntimeEnvironmentMode.FULL_WORKSTATION
        )
        try:
            code, state_without_cb = harness.m_request_json("GET", "/api/state")
            assert code == 200
            assert ApiResponseKeys.VOICE_DELAY_MS not in state_without_cb["data"]

            def Failing_Delay() -> ServiceResult[dict[str, object]]:
                """Return an error result simulating an unreadable voice delay."""
                return ServiceResult.s_Err("delay unavailable")

            controller = EngineControlController(
                harness.m_engine,
                DeviceDiscoveryService(backend=MockAudioBackendProvider()),
                harness.m_pipeline,
                harness.m_recorder,
                harness.m_browser_stream,
                get_voice_delays=Failing_Delay,
                write_lock=harness.m_write_lock,
            )
            state_res = controller.m_get_state({}, {})
            assert state_res.m_is_ok()
            payload = state_res.m_get_data()
            assert isinstance(payload, dict)
            assert ApiResponseKeys.VOICE_DELAY_MS not in payload
            assert ApiResponseKeys.NODE_DELAYS not in payload
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_mime_type_catalog_woff2_and_txt(self) -> None:
        """MimeTypeCatalog returns font/woff2 for .woff2 and UTF-8 text/plain for .txt."""
        try:
            assert MimeTypeCatalog.s_GetMimeForExtension(".woff2") == "font/woff2"
            assert MimeTypeCatalog.s_GetMimeForExtension(".WOFF2") == "font/woff2"
            assert MimeTypeCatalog.s_GetMimeForExtension(".txt") == "text/plain; charset=utf-8"
            assert MimeTypeCatalog.s_GetMimeForExtension(".TXT") == "text/plain; charset=utf-8"
        except Exception:
            raise
        finally:
            pass

    def test_settings_without_a_section_change_nothing(self, tmp_path: Path) -> None:
        """An empty document is no order to put every setting back to its default."""
        harness = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert harness.m_request_json("PUT", "/api/global", {"game_warning": False})[0] == 200
            before = harness.m_state_store.m_get_state_dict()
            for body in ({}, {"settings": {}}, {"schema_version": 9}):
                code, answer = harness.m_request_json("PUT", "/api/settings", body)
                assert code == 400, answer
            assert harness.m_state_store.m_get_state_dict() == before
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_a_refused_layout_changes_nothing(self, tmp_path: Path) -> None:
        """One bad field refuses the whole request, also the fields before it."""
        harness = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            before = harness.m_state_store.m_get_state_dict()
            moved = {"node_positions": {"node-gate": {"x": 1.0, "y": 2.0}}}
            for bad in (
                {"active_nodes": "gate"},
                {"ui": 5},
                {"ui": {"window_width": "wide"}},
                {"active_nodes": ["gate"], "ui": {"window_width": "wide"}},
            ):
                code, answer = harness.m_request_json("PUT", "/api/layout", {**moved, **bad})
                assert code == 400, answer
                assert harness.m_state_store.m_get_state_dict() == before
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_a_full_save_keeps_what_it_leaves_out(self, tmp_path: Path) -> None:
        """The page sends neither the host of the microphone, nor new fields."""
        harness = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            heard = {"selected_node_ids": ["aec"], "mode": "solo"}
            assert harness.m_request_json("POST", "/api/audition", heard)[0] == 200
            patch: dict[str, object] = {
                SettingsJsonKeys.INPUT_DEVICE_HOST_API: "MME",
                SettingsJsonKeys.MONITOR_DEVICE_NAME: "Phones",
                SettingsJsonKeys.INPUT_DEVICE_NAME: "Old mic",
            }
            changed = harness.m_state_store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeGlobal(document, patch)
            )
            assert changed.m_is_ok()
            saved = harness.m_state_store.m_get_state_dict()
            graph = saved[SettingsJsonKeys.GRAPH]
            assert isinstance(graph, dict)
            document = {
                **saved,
                SettingsJsonKeys.GLOBAL: {SettingsJsonKeys.MIC_ALIAS: "New mic"},
                SettingsJsonKeys.GRAPH: {
                    key: value for key, value in graph.items() if key != SettingsJsonKeys.AUDITION
                },
            }
            code, answer = harness.m_request_json("PUT", "/api/settings", document)
            assert code == 200, answer
            now = harness.m_state_store.m_get_state_dict()
            old_global = saved[SettingsJsonKeys.GLOBAL]
            assert isinstance(old_global, dict)
            expected = {**old_global, SettingsJsonKeys.INPUT_DEVICE_NAME: "New mic"}
            assert now[SettingsJsonKeys.GLOBAL] == expected
            assert now[SettingsJsonKeys.GRAPH] == graph
        except Exception:
            raise
        finally:
            harness.m_shutdown()
