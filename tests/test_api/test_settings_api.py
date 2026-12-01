"""End-to-end HTTP restart persistence, non-dropout updates, CLI flags, and Launcher tests."""

import json
from pathlib import Path
import socket
import urllib.error
import urllib.request

from main import (
    AppLaunchOptions,
    ApplicationLauncher,
    CliArgumentParserService,
    DefaultPipelineCatalog,
)
from src.api.audio_stream import BrowserAudioStreamService
from src.api.controllers import (
    ApiResponseKeys,
    DeviceController,
    EngineControlController,
    GraphController,
    HealthController,
    RecordingController,
    SettingsController,
    TelemetryController,
)
from src.api.routes import ApiRouter
from src.api.server import HttpControlServerService
from src.audio.devices import DeviceDiscoveryService
from src.audio.engine import AudioEngineConfig, AudioEngineService
from src.audio.recorder import DualTrackRecorderService
from src.config.schema import SettingsJsonKeys
from src.config.state_store import PipelineStateStoreService, SettingsRuntimeHydrator
from src.config.storage import LocalJsonSettingsRepository
from src.dsp.pipeline import AudioPipelineService
from src.visualizer.telemetry import TelemetryCollectorService
from tests.test_audio.test_devices import MockAudioBackendProvider
from tests.test_audio.test_engine import MockAudioStreamFactory


class PersistentApiHarness:
    """In-process live HTTP harness wired with local settings persistence in tmp_path."""

    def __init__(self, config_dir: Path, rec_dir: Path) -> None:
        self.discovery = DeviceDiscoveryService(backend=MockAudioBackendProvider())
        self.discovery.scan_devices(force_refresh=False)
        self.graph = DefaultPipelineCatalog.build_default_graph()
        self.pipeline = AudioPipelineService(graph_service=self.graph)
        self.telemetry = TelemetryCollectorService()
        self.browser_stream = BrowserAudioStreamService(chunk_frames=256)
        self.recorder = DualTrackRecorderService(storage_dir=rec_dir)
        self.stream_factory = MockAudioStreamFactory()
        self.engine = AudioEngineService(
            pipeline=self.pipeline,
            telemetry=self.telemetry,
            browser_stream=self.browser_stream,
            recorder=self.recorder,
            stream_factory=self.stream_factory,
            config=AudioEngineConfig(input_device_index=1),
        )
        self.repo = LocalJsonSettingsRepository(config_dir=config_dir)
        self.state_store = PipelineStateStoreService(repository=self.repo, debounce_sec=0.05)
        assert self.state_store.initialize().is_ok()
        self.hydrator = SettingsRuntimeHydrator(
            self.discovery, self.graph, self.pipeline, self.engine
        )
        assert self.hydrator.hydrate_runtime(self.state_store.get_document_snapshot()).is_ok()

        self.router = ApiRouter()
        self.recording_ctrl = RecordingController(
            recorder=self.recorder,
            engine=self.engine,
            pipeline=self.pipeline,
            browser_stream=self.browser_stream,
        )
        HealthController(self.engine).register_routes(self.router)
        DeviceController(self.discovery).register_routes(self.router)
        EngineControlController(
            self.engine,
            self.discovery,
            self.pipeline,
            self.recorder,
            self.browser_stream,
            state_store=self.state_store,
        ).register_routes(self.router)
        GraphController(
            self.graph,
            self.pipeline,
            state_store=self.state_store,
        ).register_routes(self.router)
        TelemetryController(self.telemetry).register_routes(self.router)
        SettingsController(
            self.state_store,
            self.hydrator,
            graph=self.graph,
        ).register_routes(self.router)
        self.recording_ctrl.register_routes(self.router)

        self.port = self._free_port()
        self.server = HttpControlServerService(
            host="127.0.0.1",
            port=self.port,
            api_router=self.router,
            browser_audio_stream=self.browser_stream,
            recording_controller=self.recording_ctrl,
        )
        assert self.server.start().is_ok()

    @staticmethod
    def _free_port() -> int:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("127.0.0.1", 0))
            return int(s.getsockname()[1])

    def request_json(
        self,
        method: str,
        path: str,
        body: dict[str, object] | str | None = None,
    ) -> tuple[int, dict[str, object]]:
        url = f"http://127.0.0.1:{self.port}{path}"
        raw_bytes: bytes | None = None
        headers: dict[str, str] = {}
        if isinstance(body, dict):
            raw_bytes = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        elif isinstance(body, str):
            raw_bytes = body.encode("utf-8")
            headers["Content-Type"] = "application/json"

        req = urllib.request.Request(url, data=raw_bytes, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return (resp.status, json.loads(resp.read().decode("utf-8")))
        except urllib.error.HTTPError as err:
            return (err.code, json.loads(err.read().decode("utf-8")))

    def shutdown(self) -> bool:
        self.engine.stop()
        self.server.stop()
        self.state_store.shutdown()
        return True


class TestSettingsPersistenceApi:
    """End-to-end restart persistence, non-dropout updates, reset, error guards, and CLI."""

    def test_http_mutations_persist_across_full_server_restart(self, tmp_path: Path) -> None:
        cfg_dir = tmp_path / "cfg"
        rec_dir = tmp_path / "rec"
        h1 = PersistentApiHarness(cfg_dir, rec_dir)
        try:
            # Mutate global settings (Adv mode, 256 samples, Legacy Headset Mic -> index 2)
            code, _ = h1.request_json(
                "PUT",
                "/api/global",
                {
                    "app_mode": "adv",
                    "active_overarching": "broadcast_pro",
                    "hardware_tier": "mid",
                    "mic": "Legacy Headset Mic",
                    "buffer": 256,
                },
            )
            assert code == 200

            # Start live monitoring, then change non-engine metadata -> stream must NOT reopen!
            assert h1.request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            open_count_before = h1.stream_factory.open_count
            code, _ = h1.request_json("PUT", "/api/global", {"hardware_tier": "budget"})
            assert code == 200
            assert h1.stream_factory.open_count == open_count_before
            assert h1.engine.is_running() is True

            # Mutate node params, bypass, active_preset set -> clear, and non-leakage check
            code, _ = h1.request_json(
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
            code, eq_upd = h1.request_json(
                "PUT",
                "/api/nodes/eq",
                {"active_preset": "clarity", "params": {"outGain": 2.0}},
            )
            assert code == 200
            assert "active_preset" not in eq_upd["data"]["params"]  # type: ignore[index]
            # Clear preset on eq explicitly
            code, _ = h1.request_json("PUT", "/api/nodes/eq", {"active_preset": None})
            assert code == 200

            # Mutate graph edges & audition
            new_edges = [
                {"fromNode": "node-input", "toNode": "node-gate", "toPin": "pin-in"},
                {"fromNode": "node-gate", "toNode": "node-output", "toPin": "pin-in"},
            ]
            code, _ = h1.request_json(
                "POST",
                "/api/graph/edges",
                {"edges": new_edges, "active_nodes": ["input", "gate", "output"]},
            )
            assert code == 200
            code, _ = h1.request_json("POST", "/api/audition", {"selected_node_ids": ["gate"]})
            assert code == 200

            # Mutate layout (positions, active_nodes, ui) & flush on shutdown
            code, _ = h1.request_json(
                "PUT",
                "/api/layout",
                {
                    "node_positions": {"node-gate": {"x": 420, "y": 190}},
                    "active_nodes": ["input", "gate", "output"],
                    "ui": {"width": 1600, "height": 900},
                },
            )
            assert code == 200
        finally:
            h1.shutdown()

        # Boot brand new server instance pointing at same config directory
        h2 = PersistentApiHarness(cfg_dir, rec_dir)
        try:
            code, state = h2.request_json("GET", "/api/state")
            assert code == 200
            data = state["data"]
            assert data["engine_config"]["buffer_size"] == 256  # type: ignore[index]
            assert data["engine_config"]["input_device_index"] == 2  # type: ignore[index]
            assert data["audition"]["selected_node_ids"] == ["gate"]  # type: ignore[index]
            graph_sec = data["graph"]  # type: ignore[index]
            assert graph_sec["ordered_ids"] == ["input", "gate", "output"]

            code, settings_resp = h2.request_json("GET", "/api/settings")
            assert code == 200
            saved = settings_resp["data"][ApiResponseKeys.SETTINGS]  # type: ignore[index]
            glob_sec = saved[SettingsJsonKeys.GLOBAL]  # type: ignore[index]
            nodes_sec = saved[SettingsJsonKeys.NODES]  # type: ignore[index]
            layout_sec = saved[SettingsJsonKeys.LAYOUT]  # type: ignore[index]
            ui_sec = saved[SettingsJsonKeys.UI]  # type: ignore[index]
            assert glob_sec[SettingsJsonKeys.HARDWARE_TIER] == "budget"  # type: ignore[index]
            assert nodes_sec["hpf"][SettingsJsonKeys.BYPASSED] is True  # type: ignore[index]
            hpf_node = nodes_sec["hpf"]  # type: ignore[index]
            assert hpf_node[SettingsJsonKeys.ACTIVE_PRESET] == "heavy_desk"
            assert hpf_node[SettingsJsonKeys.PARAMS]["cutoff"] == 110
            assert nodes_sec["eq"][SettingsJsonKeys.ACTIVE_PRESET] is None  # type: ignore[index]
            node_positions = layout_sec[SettingsJsonKeys.NODE_POSITIONS]  # type: ignore[index]
            gate_pos = node_positions["node-gate"]
            assert gate_pos["x"] == 420.0
            assert ui_sec[SettingsJsonKeys.WINDOW_WIDTH] == 1600  # type: ignore[index]

            # Valid PUT /api/settings replaces document and hydrates runtime cleanly
            full_doc = dict(saved)  # type: ignore[arg-type]
            full_doc_nodes = dict(full_doc[SettingsJsonKeys.NODES])  # type: ignore[arg-type]
            full_doc_nodes["gate"] = {
                "enabled": True,
                "mode": "adv",
                "params": {"thresh": -31.0},
            }
            full_doc[SettingsJsonKeys.NODES] = full_doc_nodes
            code, put_res = h2.request_json("PUT", "/api/settings", {"settings": full_doc})
            assert code == 200
            gate_node = h2.graph.get_node("gate").get_data()
            assert gate_node is not None and gate_node.get_all_parameters()["thresh"] == -31.0

            # Explicit save & reset endpoints (reset clears custom extra node params too)
            h2.request_json("PUT", "/api/nodes/eq", {"params": {"trim": -5.0}})
            code, save_res = h2.request_json("POST", "/api/settings/save", {})
            assert code == 200 and save_res["success"] is True

            code, reset_res = h2.request_json("POST", "/api/settings/reset", {})
            assert code == 200
            reset_settings = reset_res["data"][ApiResponseKeys.SETTINGS]  # type: ignore[index]
            reset_glob = reset_settings[SettingsJsonKeys.GLOBAL]  # type: ignore[index]
            reset_graph = reset_settings[SettingsJsonKeys.GRAPH]  # type: ignore[index]
            assert reset_glob[SettingsJsonKeys.BUFFER_SIZE] == 128  # type: ignore[index]
            assert len(reset_graph[SettingsJsonKeys.EDGES]) == 8  # type: ignore[index]
            eq_live = h2.graph.get_node("eq").get_data()
            assert eq_live is not None and "trim" not in eq_live.get_all_parameters()

            # Validation guards return 400
            assert h2.request_json("PUT", "/api/global", {"buffer": 0})[0] == 400
            assert h2.request_json("PUT", "/api/global", {"app_mode": "invalid"})[0] == 400
            assert h2.request_json("PUT", "/api/global", '{"buffer": NaN}')[0] == 400
            assert h2.request_json("PUT", "/api/layout", {})[0] == 400
            assert h2.request_json("PUT", "/api/layout", {"ui": {"width": "bad"}})[0] == 400
            assert h2.request_json("PUT", "/api/settings", {"schema_version": 99})[0] == 400
            assert (
                h2.request_json(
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
                h2.request_json(
                    "PUT",
                    "/api/settings",
                    {"graph": {"audition": {"selected_node_ids": ["<img src=x>"]}}},
                )[0]
                == 400
            )
        finally:
            h2.shutdown()

    def test_cli_flags_and_application_launcher_no_persist(self, tmp_path: Path) -> None:
        cfg_dir = tmp_path / "cli_cfg"
        parsed = CliArgumentParserService.parse_arguments(
            ["--config-dir", str(cfg_dir), "--no-persist", "-hl"]
        )
        assert parsed.is_ok()
        opts = parsed.get_data()
        assert opts is not None
        assert opts.get_config_dir() == cfg_dir
        assert opts.is_no_persist() is True
        assert opts.is_headless() is True

        # Launcher in --no-persist mode with mock discovery does not write disk
        free_port = PersistentApiHarness._free_port()
        launcher = ApplicationLauncher(
            AppLaunchOptions(
                enable_http=True,
                http_port=free_port,
                http_host="127.0.0.1",
                no_gui=True,
                config_dir=cfg_dir,
                no_persist=True,
            ),
            discovery=DeviceDiscoveryService(backend=MockAudioBackendProvider()),
        )
        try:
            assert launcher.start().is_ok()
            assert launcher.get_state_store().update_ui_window(720, 480).is_ok()
        finally:
            assert launcher.stop().is_ok()
        assert (cfg_dir / "settings.json").exists() is False
