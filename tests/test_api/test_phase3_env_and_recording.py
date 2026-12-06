"""End-to-end HTTP integration tests for Implemented-Only Testing Env, Validation/Preview, and A/B
Recording.
"""

import json
import re
import socket
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np

from main import DefaultPipelineCatalog
from src.api import (
    ApiRouter,
    BrowserAudioStreamService,
    DeviceController,
    EngineControlController,
    GraphController,
    HealthController,
    HttpControlServerService,
    RecordingController,
    SettingsController,
    TelemetryController,
)
from src.audio import (
    AudioEngineConfig,
    AudioEngineService,
    DeviceDiscoveryService,
    DualTrackRecorderService,
    LoopbackReferenceService,
)
from src.config import (
    EnvironmentJsonKeys,
    LocalJsonSettingsRepository,
    PipelineStateStoreService,
    RuntimeEnvironmentMode,
    RuntimeEnvironmentPolicy,
    SettingsRuntimeHydrator,
    UserSettingsDocument,
)
from src.dsp_graph import AudioPipelineService, AuditionMode
from src.visualizer import TelemetryCollectorService
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.test_api.test_m09_io_and_aec_api import ApiMockLoopbackFactory


class ImplementedEnvApiHarness:
    """In-process persistent HTTP server booted in IMPLEMENTED_ONLY testing mode."""

    def __init__(self, cfg_dir: Path, rec_dir: Path) -> None:
        self.env_policy = RuntimeEnvironmentPolicy(mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY)
        self.discovery = DeviceDiscoveryService(backend=MockAudioBackendProvider())
        self.graph = DefaultPipelineCatalog.s_BuildGraph(
            env_mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY,
            env_policy=self.env_policy,
        )
        self.pipeline = AudioPipelineService(graph_service=self.graph)
        self.telemetry = TelemetryCollectorService()
        self.browser_stream = BrowserAudioStreamService(chunk_frames=256)
        self.recorder = DualTrackRecorderService(
            storage_dir=rec_dir,
            environment_mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY.value,
        )
        self.stream_factory = MockAudioStreamFactory()
        self.loopback_service = LoopbackReferenceService(factory=ApiMockLoopbackFactory())
        self.engine = AudioEngineService(
            pipeline=self.pipeline,
            telemetry=self.telemetry,
            browser_stream=self.browser_stream,
            recorder=self.recorder,
            loopback_service=self.loopback_service,
            stream_factory=self.stream_factory,
            config=AudioEngineConfig(input_device_index=1),
        )
        self.repo = LocalJsonSettingsRepository(config_dir=cfg_dir)
        self.state_store = PipelineStateStoreService(
            repository=self.repo,
            debounce_sec=0.05,
            env_policy=self.env_policy,
            graph=self.graph,
        )
        self.state_store.m_initialize()
        self.hydrator = SettingsRuntimeHydrator(
            discovery=self.discovery,
            graph=self.graph,
            pipeline=self.pipeline,
            engine=self.engine,
            env_policy=self.env_policy,
        )
        self.hydrator.m_hydrate_runtime(self.state_store.m_get_document_snapshot())

        self.router = ApiRouter()
        self.recording_ctrl = RecordingController(
            recorder=self.recorder,
            engine=self.engine,
            pipeline=self.pipeline,
            browser_stream=self.browser_stream,
            discovery=self.discovery,
        )
        HealthController(self.engine).m_register_routes(self.router)
        DeviceController(self.discovery).m_register_routes(self.router)
        EngineControlController(
            self.engine,
            self.discovery,
            self.pipeline,
            self.recorder,
            self.browser_stream,
            state_store=self.state_store,
            env_policy=self.env_policy,
        ).m_register_routes(self.router)
        GraphController(
            self.graph,
            self.pipeline,
            state_store=self.state_store,
            env_policy=self.env_policy,
        ).m_register_routes(self.router)
        TelemetryController(self.telemetry).m_register_routes(self.router)
        SettingsController(
            self.state_store,
            self.hydrator,
            graph=self.graph,
            env_policy=self.env_policy,
        ).m_register_routes(self.router)
        self.recording_ctrl.m_register_routes(self.router)

        self.port = self._free_port()
        self.server = HttpControlServerService(
            host="127.0.0.1",
            port=self.port,
            api_router=self.router,
            browser_audio_stream=self.browser_stream,
            recording_controller=self.recording_ctrl,
        )
        assert self.server.m_start().m_is_ok()

    @staticmethod
    def _free_port() -> int:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("127.0.0.1", 0))
            return int(s.getsockname()[1])

    def request_json(
        self,
        method: str,
        path: str,
        body: dict[str, object] | None = None,
    ) -> tuple[int, dict[str, Any]]:
        url = f"http://127.0.0.1:{self.port}{path}"
        raw_bytes: bytes | None = None
        headers: dict[str, str] = {}
        if body is not None:
            raw_bytes = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url=url, data=raw_bytes, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=4.0) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode("utf-8"))

    def shutdown(self) -> None:
        if self.recorder.m_is_recording():
            self.recorder.m_stop_recording()
        self.engine.m_stop()
        self.state_store.m_shutdown()
        self.server.m_stop()


class TestPhase3EnvAndRecordingApi:
    """Verifies implemented-only HTTP enforcement, live preview/rollback, and manifest tagging."""

    def test_implemented_only_locks_unimplemented_nodes_across_rest_api(
        self, tmp_path: Path
    ) -> None:
        h = ImplementedEnvApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, state = h.request_json("GET", "/api/state")
            assert code == 200
            env = (
                state["data"][EnvironmentJsonKeys.MODE]
                if EnvironmentJsonKeys.MODE in state["data"]
                else state["data"]["environment"]
            )  # type: ignore[index]
            assert env[EnvironmentJsonKeys.IMPLEMENTED_ONLY] is True
            assert env[EnvironmentJsonKeys.IMPLEMENTED_NODES] == [
                "input",
                "aec",
                "gate",
                "comp",
                "limiter",
                "output",
            ]
            assert "hpf" in env[EnvironmentJsonKeys.LOCKED_NODES]
            assert "comp" not in env[EnvironmentJsonKeys.LOCKED_NODES]
            assert "limiter" not in env[EnvironmentJsonKeys.LOCKED_NODES]

            code, graph_resp = h.request_json("GET", "/api/graph")
            assert code == 200
            assert graph_resp["data"]["ordered_ids"] == [
                "input",
                "aec",
                "gate",
                "comp",
                "limiter",
                "output",
            ]

            # Unimplemented node update, graph rewire, audition, and settings import must be blocked
            # (400)
            code, _ = h.request_json("PUT", "/api/nodes/hpf", {"params": {"cutoff": 100.0}})
            assert code == 400

            code, _ = h.request_json(
                "POST",
                "/api/graph/edges",
                {
                    "edges": [
                        {"fromNode": "node-input", "toNode": "node-hpf", "toPin": "pin-in"},
                        {"fromNode": "node-hpf", "toNode": "node-output", "toPin": "pin-in"},
                    ]
                },
            )
            assert code == 400

            code, _ = h.request_json("POST", "/api/audition", {"selected_node_ids": ["eq"]})
            assert code == 400

            code, _ = h.request_json("PUT", "/api/nodes/comp", {"params": {"ratio": 3.0}})
            assert code == 200

            code, cur_settings = h.request_json("GET", "/api/settings")
            assert code == 200
            bad_doc = dict(cur_settings["data"]["settings"])  # type: ignore[index]
            bad_doc["graph"]["active_nodes"] = ["input", "hpf", "output"]
            code, _ = h.request_json("PUT", "/api/settings", {"settings": bad_doc})
            assert code == 400
        finally:
            h.shutdown()

    def test_live_preview_skips_disk_persist_and_invalid_param_rolls_back(
        self, tmp_path: Path
    ) -> None:
        h = ImplementedEnvApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            # Flush initial baseline so save_count is known
            code, _ = h.request_json("POST", "/api/settings/save", {})
            assert code == 200
            _, st0 = h.request_json("GET", "/api/state")
            save_count_before = st0["data"]["settings_status"]["save_count"]  # type: ignore[index]

            # Valid preview updates live node without dirtying/saving settings_store
            code, upd = h.request_json(
                "PUT",
                "/api/nodes/input",
                {"preview": True, "params": {"trim": 6.0}},
            )
            assert code == 200
            assert upd["data"]["params"]["trim"] == 6.0
            assert h.state_store.m_get_sync_status().m_is_dirty() is False
            time.sleep(0.09)
            _, st1 = h.request_json("GET", "/api/state")
            assert st1["data"]["settings_status"]["save_count"] == save_count_before

            # Invalid param must return HTTP 400 and atomically keep prior valid value (6.0)
            code, err_resp = h.request_json(
                "PUT",
                "/api/nodes/input",
                {"bypassed": True, "params": {"trim": "not-valid"}},
            )
            assert code == 400
            assert err_resp["success"] is False

            _, cur_node = h.request_json("GET", "/api/nodes/input")
            assert cur_node["data"]["enabled"] is True
            assert cur_node["data"]["params"]["trim"] == 6.0

            # Final OK (preview omitted / false) marks dirty & persists
            code, _ = h.request_json(
                "PUT",
                "/api/nodes/input",
                {"preview": False, "params": {"trim": -3.0}},
            )
            assert code == 200
            time.sleep(0.12)
            _, st2 = h.request_json("GET", "/api/state")
            assert st2["data"]["settings_status"]["save_count"] > save_count_before
        finally:
            h.shutdown()

    def test_ab_recording_in_test_env_tags_manifest_and_preserves_wavs(
        self, tmp_path: Path
    ) -> None:
        h = ImplementedEnvApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.request_json("PUT", "/api/global", {"input_device_index": 2})[0] == 200
            assert h.request_json("PUT", "/api/nodes/output", {"params": {"trim": -6.0}})[0] == 200
            assert (
                h.request_json("POST", "/api/audition", {"selected_node_ids": ["output"]})[0] == 200
            )
            assert h.request_json("POST", "/api/recordings/start", {})[0] == 200

            # Push deterministic sine into mock input stream
            t = np.arange(128, dtype=np.float32) / 48000.0
            mic_block = (0.4 * np.sin(2.0 * np.pi * 440.0 * t)).astype(np.float32).reshape(128, 1)
            assert h.stream_factory.m_last_stream is not None
            for _ in range(8):
                h.stream_factory.m_last_stream.m_inject_samples(mic_block)
            deadline = time.monotonic() + 2.0
            while h.engine.m_get_blocks_processed() < 8 and time.monotonic() < deadline:
                time.sleep(0.005)
            time.sleep(0.03)

            code, stop_resp = h.request_json("POST", "/api/recordings/stop", {})
            assert code == 200
            manifest = stop_resp["data"]  # type: ignore[assignment]
            assert manifest["environment_mode"] == "implemented_only"
            assert manifest["frame_count"] > 0
            assert manifest["rms_delta_db"] < -5.0
            assert manifest["input_device_name"] == "Legacy Headset Mic"
            assert manifest["input_device_index"] == 2
            assert (
                manifest["node_params_snapshot"]["input"]["params"]["dev"] == "Legacy Headset Mic"
            )
        finally:
            h.shutdown()

    def test_live_input_gain_output_cap_and_multi_order_audition_via_http(
        self, tmp_path: Path
    ) -> None:
        h = ImplementedEnvApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            # Preview input trim = -12.04 dB (0.25x) while auditioning Mic Input directly
            assert (
                h.request_json(
                    "PUT", "/api/nodes/input", {"preview": True, "params": {"trim": -12.0412}}
                )[0]
                == 200
            )
            code, aud_in = h.request_json("POST", "/api/audition", {"selected_node_ids": ["input"]})
            assert code == 200 and aud_in["data"]["mode"] == "input"

            # Wait/process live block via mock stream to verify input node monitor scaling
            assert h.request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            assert h.stream_factory.m_last_stream is not None
            before = h.engine.m_get_blocks_processed()
            h.stream_factory.m_last_stream.m_inject_samples(
                np.full((128, 1), 0.8, dtype=np.float32)
            )
            deadline = time.monotonic() + 2.0
            while h.engine.m_get_blocks_processed() < before + 1 and time.monotonic() < deadline:
                time.sleep(0.005)
            snap = h.telemetry.m_get_snapshot_dict()
            # 0.8 * 0.25 = 0.2 -> -13.98 dBFS
            assert float(str(snap["output_peak_dbfs"])) < -12.0

            # Multi-select output + input out of order -> reordered to ["input", "output"] (Chain)
            code, aud_chain = h.request_json(
                "POST",
                "/api/audition",
                {"selected_node_ids": ["output", "input"]},
            )
            assert code == 200
            assert aud_chain["data"]["mode"] == "multi"
            assert aud_chain["data"]["selected_node_ids"] == ["input", "output"]

            # Switch to output with +18 dB boost and outputCap = -12.04 dBFS -> capped at ~0.25 (-12
            # dBFS)
            assert (
                h.request_json("PUT", "/api/nodes/input", {"params": {"trim": 12.0412}})[0] == 200
            )
            assert (
                h.request_json(
                    "PUT", "/api/nodes/output", {"params": {"gain": 6.0, "outputCap": -12.0412}}
                )[0]
                == 200
            )
            assert (
                h.request_json("POST", "/api/audition", {"selected_node_ids": ["output"]})[0] == 200
            )
            before2 = h.engine.m_get_blocks_processed()
            h.stream_factory.m_last_stream.m_inject_samples(
                np.full((128, 1), 0.8, dtype=np.float32)
            )
            deadline = time.monotonic() + 2.0
            while h.engine.m_get_blocks_processed() < before2 + 1 and time.monotonic() < deadline:
                time.sleep(0.005)
            # Clear peaks before steady check or verify PCM chunk directly
            pcm = np.frombuffer(h.browser_stream.m_read_pcm_chunk(128), dtype="<f4")
            assert np.max(np.abs(pcm)) <= 0.26
        finally:
            h.shutdown()

    def test_strict_multi_mode_single_and_empty_audition_http_and_hydration(
        self, tmp_path: Path
    ) -> None:
        h = ImplementedEnvApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            assert h.stream_factory.m_last_stream is not None
            # Set large gain on input (+12 dB) and moderate outputCap (-12 dB -> ~0.25)
            assert (
                h.request_json("PUT", "/api/nodes/input", {"params": {"trim": 12.0412}})[0] == 200
            )
            assert (
                h.request_json(
                    "PUT", "/api/nodes/output", {"params": {"gain": 0.0, "outputCap": -12.0412}}
                )[0]
                == 200
            )

            # Toggle input OFF leaving strictly ["output"] with explicit mode="multi"
            code, aud_out = h.request_json(
                "POST",
                "/api/audition",
                {"selected_node_ids": ["output"], "mode": "multi"},
            )
            assert code == 200
            assert aud_out["data"]["mode"] == "multi"
            assert aud_out["data"]["selected_node_ids"] == ["output"]

            # Feed 0.1 amplitude across 4 blocks (512 samples > 240-sample crossfade)
            for _ in range(4):
                before = h.engine.m_get_blocks_processed()
                h.stream_factory.m_last_stream.m_inject_samples(
                    np.full((128, 1), 0.1, dtype=np.float32)
                )
                deadline = time.monotonic() + 2.0
                while (
                    h.engine.m_get_blocks_processed() < before + 1 and time.monotonic() < deadline
                ):
                    time.sleep(0.005)
            pcm_out_only = np.frombuffer(h.browser_stream.m_read_pcm_chunk(512), dtype="<f4")
            assert len(pcm_out_only) >= 512
            assert np.max(np.abs(pcm_out_only[-128:])) <= 0.12

            # Toggle ALL nodes OFF -> explicit mode="multi" with [] -> Raw Bypass (No Nodes)
            code_empty, aud_empty = h.request_json(
                "POST",
                "/api/audition",
                {"selected_node_ids": [], "mode": "multi"},
            )
            assert code_empty == 200
            assert aud_empty["data"]["mode"] == "multi"
            assert aud_empty["data"]["selected_node_ids"] == []
            assert aud_empty["data"]["label"] == "Raw Bypass (No Nodes)"

            for _ in range(4):
                before2 = h.engine.m_get_blocks_processed()
                h.stream_factory.m_last_stream.m_inject_samples(
                    np.full((128, 1), 0.6, dtype=np.float32)
                )
                deadline = time.monotonic() + 2.0
                while (
                    h.engine.m_get_blocks_processed() < before2 + 1 and time.monotonic() < deadline
                ):
                    time.sleep(0.005)
            pcm_raw = np.frombuffer(h.browser_stream.m_read_pcm_chunk(512), dtype="<f4")
            # Raw passthrough skips -12 dB outputCap so steady-state tail remains around 0.6
            assert len(pcm_raw) >= 512
            assert np.max(np.abs(pcm_raw[-128:])) >= 0.5

            # Invalid audition mode returns HTTP 400
            code_bad, _ = h.request_json(
                "POST",
                "/api/audition",
                {"selected_node_ids": ["input"], "mode": "bogus"},
            )
            assert code_bad == 400

            # Persistence round-trip via UserSettingsDocument + SettingsRuntimeHydrator for 0-node
            # and 1-node multi
            doc_empty_res = UserSettingsDocument.s_FromDict(
                h.state_store.m_get_state_dict(), strict=True
            )
            doc_empty = doc_empty_res.m_get_data()
            assert doc_empty_res.m_is_ok() and doc_empty is not None
            assert doc_empty.m_get_audition().m_get_mode() == AuditionMode.MULTI_SUBCHAIN
            assert doc_empty.m_get_audition().m_get_selected_ids() == ()

            hydrator = SettingsRuntimeHydrator(
                discovery=h.discovery,
                graph=h.graph,
                pipeline=h.pipeline,
                engine=h.engine,
                env_policy=h.env_policy,
            )
            assert hydrator.m_hydrate_runtime(doc_empty, preserve_monitor=True).m_is_ok()
            assert h.pipeline.m_get_audition_selection().m_get_mode() == AuditionMode.MULTI_SUBCHAIN
            assert h.pipeline.m_get_audition_selection().m_get_selected_ids() == ()

            assert (
                h.request_json(
                    "POST",
                    "/api/audition",
                    {"selected_node_ids": ["output"], "mode": "multi"},
                )[0]
                == 200
            )
            doc_out = UserSettingsDocument.s_FromDict(
                h.state_store.m_get_state_dict(), strict=True
            ).m_get_data()
            assert doc_out is not None
            assert hydrator.m_hydrate_runtime(doc_out, preserve_monitor=True).m_is_ok()
            assert h.pipeline.m_get_audition_selection().m_get_mode() == AuditionMode.MULTI_SUBCHAIN
            assert h.pipeline.m_get_audition_selection().m_get_selected_ids() == ("output",)
        finally:
            h.shutdown()

    def test_ui_html_has_headphones_monitor_button_for_all_canvas_nodes(self) -> None:
        html_path = Path(__file__).resolve().parents[2] / "design" / "mockup" / "index.html"
        html = html_path.read_text(encoding="utf-8")
        expected_nodes = (
            "input",
            "aec",
            "anc_input",
            "anc_filter",
            "gate",
            "denoise",
            "hpf",
            "comp",
            "eq",
            "limiter",
            "output",
        )
        for nid in expected_nodes:
            pattern = (
                rf'class="node-monitor-btn"[^>]*data-node="{re.escape(nid)}"'
                rf"[^>]*toggleNodeMonitor\(\'{re.escape(nid)}\'\)"
            )
            assert re.search(pattern, html, re.DOTALL), (
                f"Missing headphones toggle button for {nid}"
            )
