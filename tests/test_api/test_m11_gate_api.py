"""End-to-end HTTP integration tests for Milestone 11 Noise Gate & Default Chain Ordering."""

import json
import math
import re
import socket
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np

from main import DefaultPipelineCatalog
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
)
from src.dsp_core import NodeConfigMode, NodeIds
from src.dsp_graph import AudioPipelineService
from src.dsp_nodes.gate import (
    GateConstants,
    GateDetectMode,
    GateParamKeys,
    GateState,
    GateTelemetryKeys,
)
from src.visualizer import TelemetryCollectorService
from tests.test_api.test_m09_io_and_aec_api import ApiMockLoopbackFactory
from tests.test_audio.test_devices import MockAudioBackendProvider
from tests.test_audio.test_engine import MockAudioStreamFactory


class M11GateApiHarness:
    """In-process persistent HTTP server booted in IMPLEMENTED_ONLY mode with mock mic & loopback.
    """

    def __init__(self, cfg_dir: Path, rec_dir: Path) -> None:
        self.env_policy = RuntimeEnvironmentPolicy(mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY)
        self.discovery = DeviceDiscoveryService(backend=MockAudioBackendProvider())
        self.graph = DefaultPipelineCatalog.build_graph(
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
        self.loopback_factory = ApiMockLoopbackFactory()
        self.loopback_service = LoopbackReferenceService(factory=self.loopback_factory)
        self.stream_factory = MockAudioStreamFactory()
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
        assert self.state_store.m_initialize().m_is_ok()
        self.hydrator = SettingsRuntimeHydrator(
            discovery=self.discovery,
            graph=self.graph,
            pipeline=self.pipeline,
            engine=self.engine,
            env_policy=self.env_policy,
        )
        assert self.hydrator.m_hydrate_runtime(self.state_store.m_get_document_snapshot()).m_is_ok()

        self.router = ApiRouter()
        self.recording_ctrl = RecordingController(
            recorder=self.recorder,
            engine=self.engine,
            pipeline=self.pipeline,
            browser_stream=self.browser_stream,
        )
        HealthController(self.engine).register_routes(self.router)
        DeviceController(self.discovery, loopback_service=self.loopback_service).register_routes(
            self.router
        )
        EngineControlController(
            self.engine,
            self.discovery,
            self.pipeline,
            self.recorder,
            self.browser_stream,
            state_store=self.state_store,
            env_policy=self.env_policy,
        ).register_routes(self.router)
        GraphController(
            self.graph,
            self.pipeline,
            state_store=self.state_store,
            env_policy=self.env_policy,
            engine=self.engine,
        ).register_routes(self.router)
        TelemetryController(self.telemetry).register_routes(self.router)
        SettingsController(
            self.state_store,
            self.hydrator,
            graph=self.graph,
            env_policy=self.env_policy,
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
        assert self.server.start().m_is_ok()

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
    ) -> tuple[int, dict[str, Any]]:
        """Issue JSON HTTP request against local harness server."""
        url = f"http://127.0.0.1:{self.port}{path}"
        raw_bytes: bytes | None = None
        headers: dict[str, str] = {}
        if isinstance(body, dict):
            raw_bytes = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        elif isinstance(body, str):
            raw_bytes = body.encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url=url, data=raw_bytes, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=4.0) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode("utf-8"))

    def shutdown(self) -> bool:
        """Stop recorder, audio engine, loopback, state store, and HTTP server cleanly."""
        if self.recorder.m_is_recording():
            self.recorder.m_stop_recording()
        self.engine.m_stop()
        self.loopback_service.m_stop()
        self.state_store.m_shutdown()
        self.server.stop()
        return True


class TestM11NoiseGateApi:
    """End-to-end HTTP integration coverage for Milestone 11 Noise Gate."""

    def test_fresh_test_env_boot_chain_and_gate_defaults(self, tmp_path: Path) -> None:
        """Fresh --test-env boot produces input->aec->gate->comp->limiter->output and returns
        NoiseGateNode defaults.
        """
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code_g, graph_resp = h.request_json("GET", "/api/graph")
            assert code_g == 200
            assert graph_resp["data"]["ordered_ids"] == [
                "input",
                "aec",
                "gate",
                "comp",
                "limiter",
                "output",
            ]

            code_s, state_resp = h.request_json("GET", "/api/state")
            assert code_s == 200
            env = state_resp["data"][ApiResponseKeys.ENVIRONMENT]  # type: ignore[index]
            assert env[EnvironmentJsonKeys.IMPLEMENTED_NODES] == [
                "input",
                "aec",
                "gate",
                "comp",
                "limiter",
                "output",
            ]

            code_n, node_resp = h.request_json("GET", "/api/nodes/gate")
            assert code_n == 200
            params = node_resp["data"]["params"]  # type: ignore[index]
            assert params[GateParamKeys.THRESH] == GateConstants.DEFAULT_THRESH_DB
            assert params[GateParamKeys.CLOSE_THRESH] == GateConstants.DEFAULT_CLOSE_THRESH_DB
            assert params[GateParamKeys.FLOOR] == GateConstants.DEFAULT_FLOOR_DB
            assert params[GateParamKeys.DETECT_MODE] == GateDetectMode.RMS.value
        finally:
            h.shutdown()

    def test_gate_param_updates_presets_preview_and_atomic_rollback(self, tmp_path: Path) -> None:
        """PUT /api/nodes/gate supports Basic/Advanced updates, presets, preview, and 400 rollback.
        """
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.request_json("POST", "/api/settings/save", {})[0] == 200
            _, st0 = h.request_json("GET", "/api/state")
            save_count_before = st0["data"]["settings_status"]["save_count"]  # type: ignore[index]

            # Basic mode update with preview=True (does not dirty/persist)
            code, resp = h.request_json(
                "PUT",
                "/api/nodes/gate",
                {
                    "preview": True,
                    "mode": NodeConfigMode.BASIC.value,
                    "active_preset": "tight_mech",
                    "params": {GateParamKeys.THRESH: -36.0},
                },
            )
            assert code == 200
            assert resp["data"]["params"][GateParamKeys.THRESH] == -36.0
            assert h.state_store.m_get_sync_status().m_is_dirty() is False
            time.sleep(0.08)
            _, st1 = h.request_json("GET", "/api/state")
            assert st1["data"]["settings_status"]["save_count"] == save_count_before

            # Advanced mode persisted update
            code_adv, resp_adv = h.request_json(
                "PUT",
                "/api/nodes/gate",
                {
                    "preview": False,
                    "mode": NodeConfigMode.ADVANCED.value,
                    "active_preset": "studio_clean",
                    "params": {
                        GateParamKeys.THRESH: -38.0,
                        GateParamKeys.CLOSE_THRESH: -46.0,
                        GateParamKeys.ATTACK: 3.5,
                        GateParamKeys.HOLD: 80.0,
                        GateParamKeys.RELEASE: 150.0,
                        GateParamKeys.FLOOR: -72.0,
                        GateParamKeys.DETECT_MODE: GateDetectMode.PEAK.value,
                    },
                },
            )
            assert code_adv == 200
            adv_params = resp_adv["data"]["params"]  # type: ignore[index]
            assert adv_params[GateParamKeys.THRESH] == -38.0
            assert adv_params[GateParamKeys.CLOSE_THRESH] == -46.0
            assert adv_params[GateParamKeys.ATTACK] == 3.5
            assert adv_params[GateParamKeys.HOLD] == 80.0
            assert adv_params[GateParamKeys.RELEASE] == 150.0
            assert adv_params[GateParamKeys.FLOOR] == -72.0
            assert adv_params[GateParamKeys.DETECT_MODE] == GateDetectMode.PEAK.value

            # Invalid / bool / NaN payloads must return HTTP 400 and atomically preserve prior valid
            # state
            invalid_payloads: list[dict[str, object] | str] = [
                {"params": {GateParamKeys.THRESH: 5.0}},
                {"params": {GateParamKeys.THRESH: True}},
                {"params": {GateParamKeys.CLOSE_THRESH: -120.0}},
                {"params": {GateParamKeys.CLOSE_THRESH: False}},
                {"params": {GateParamKeys.ATTACK: 0.1}},
                {"params": {GateParamKeys.HOLD: -5.0}},
                {"params": {GateParamKeys.RELEASE: 2500.0}},
                {"params": {GateParamKeys.FLOOR: 1.0}},
                {"params": {GateParamKeys.DETECT_MODE: "InvalidMode"}},
                '{"params": {"thresh": NaN}}',
            ]
            for bad in invalid_payloads:
                code_err, _ = h.request_json("PUT", "/api/nodes/gate", bad)
                assert code_err == 400, f"Expected 400 for payload: {bad}"

            # Verify atomic rollback preserved previous valid parameters
            _, cur = h.request_json("GET", "/api/nodes/gate")
            cur_params = cur["data"]["params"]  # type: ignore[index]
            assert cur_params[GateParamKeys.THRESH] == -38.0
            assert cur_params[GateParamKeys.CLOSE_THRESH] == -46.0
            assert cur_params[GateParamKeys.DETECT_MODE] == GateDetectMode.PEAK.value
        finally:
            h.shutdown()

    def test_live_stream_idle_suppression_and_speech_passthrough_telemetry(
        self, tmp_path: Path
    ) -> None:
        """Live mock stream suppresses -70 dBFS idle noise (~ -80 dB) and passes -12 dBFS speech."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            assert h.stream_factory.last_stream is not None

            # Phase 1: Inject -70 dBFS ambient noise block-by-block
            amp_noise = float(10.0 ** (-70.0 / 20.0))
            t = np.arange(128, dtype=np.float32) / 48000.0
            noise_block = (
                (amp_noise * np.sin(2.0 * np.pi * 300.0 * t)).astype(np.float32).reshape(128, 1)
            )
            for _ in range(6):
                before = h.engine.m_get_blocks_processed()
                h.stream_factory.last_stream.inject_samples(noise_block)
                deadline = time.monotonic() + 2.0
                while (
                    h.engine.m_get_blocks_processed() < before + 1 and time.monotonic() < deadline
                ):
                    time.sleep(0.005)

            code_tel, tel = h.request_json("GET", "/api/telemetry/snapshot")
            assert code_tel == 200
            gate_cm = tel["data"]["node_metrics"]["gate"]["custom_metrics"]  # type: ignore[index]
            assert gate_cm[GateTelemetryKeys.GATE_STATE] == GateState.CLOSED.value
            assert gate_cm[GateTelemetryKeys.INPUT_ENV_DBFS] < -55.0
            assert abs(float(gate_cm[GateTelemetryKeys.GAIN_REDUCTION_DB]) - 40.0) <= 0.5  # type: ignore[arg-type]

            # Verify output PCM is attenuated by Clean Room -40 dB default floor and drain buffer
            pcm_closed = np.frombuffer(h.browser_stream.read_pcm_chunk(6 * 128), dtype="<f4")
            assert len(pcm_closed) >= 128
            assert float(np.max(np.abs(pcm_closed[-128:]))) < amp_noise * 0.015

            # Phase 2: Inject -12 dBFS speech sine wave block-by-block (~42 ms to settle into OPEN)
            amp_speech = float(10.0 ** (-12.0 / 20.0))
            speech_block = (
                (amp_speech * np.sin(2.0 * np.pi * 440.0 * t)).astype(np.float32).reshape(128, 1)
            )
            for _ in range(16):
                before2 = h.engine.m_get_blocks_processed()
                h.stream_factory.last_stream.inject_samples(speech_block)
                deadline2 = time.monotonic() + 2.0
                while (
                    h.engine.m_get_blocks_processed() < before2 + 1
                    and time.monotonic() < deadline2
                ):
                    time.sleep(0.005)

            code_tel2, tel2 = h.request_json("GET", "/api/telemetry/snapshot")
            assert code_tel2 == 200
            gate_cm2 = tel2["data"]["node_metrics"]["gate"]["custom_metrics"]  # type: ignore[index]
            assert gate_cm2[GateTelemetryKeys.GATE_STATE] == GateState.OPEN.value
            assert gate_cm2[GateTelemetryKeys.GAIN_REDUCTION_DB] < 0.5

            pcm_open = np.frombuffer(h.browser_stream.read_pcm_chunk(16 * 128), dtype="<f4")
            assert len(pcm_open) >= 128
            assert float(np.max(np.abs(pcm_open[-128:]))) >= amp_speech * 0.7
        finally:
            h.shutdown()

    def test_optionality_rewiring_and_settings_restart_hydration(self, tmp_path: Path) -> None:
        """Remove gate, remove aec, remove both, re-add, and verify settings persist across restart.
        """
        cfg_dir = tmp_path / "cfg"
        rec_dir = tmp_path / "rec"
        h1 = M11GateApiHarness(cfg_dir, rec_dir)
        try:
            # 1. Remove gate -> [input, aec, output]
            code, resp = h1.request_json(
                "POST",
                "/api/graph/edges",
                {
                    "active_nodes": ["input", "aec", "output"],
                    "edges": [
                        {"fromNode": "node-input", "toNode": "node-aec", "toPin": "pin-in"},
                        {"fromNode": "node-aec", "toNode": "node-output", "toPin": "pin-in"},
                    ],
                },
            )
            assert code == 200
            assert resp["data"]["ordered_ids"] == ["input", "aec", "output"]

            # 2. Remove aec (restore gate) -> [input, gate, output] and loopback disabled
            code, resp = h1.request_json(
                "POST",
                "/api/graph/edges",
                {
                    "active_nodes": ["input", "gate", "output"],
                    "edges": [
                        {"fromNode": "node-input", "toNode": "node-gate", "toPin": "pin-in"},
                        {"fromNode": "node-gate", "toNode": "node-output", "toPin": "pin-in"},
                    ],
                },
            )
            assert code == 200
            assert resp["data"]["ordered_ids"] == ["input", "gate", "output"]
            assert h1.loopback_service.m_is_enabled() is False

            # 3. Remove both -> [input, output]
            code, resp = h1.request_json(
                "POST",
                "/api/graph/edges",
                {
                    "active_nodes": ["input", "output"],
                    "edges": [
                        {"fromNode": "node-input", "toNode": "node-output", "toPin": "pin-in"},
                    ],
                },
            )
            assert code == 200
            assert resp["data"]["ordered_ids"] == ["input", "output"]

            # 4. Re-add both -> [input, aec, gate, output] and customize gate params
            code, resp = h1.request_json(
                "POST",
                "/api/graph/edges",
                {
                    "active_nodes": ["input", "aec", "gate", "output"],
                    "edges": [
                        {"fromNode": "node-input", "toNode": "node-aec", "toPin": "pin-in"},
                        {"fromNode": "node-aec", "toNode": "node-gate", "toPin": "pin-in"},
                        {"fromNode": "node-gate", "toNode": "node-output", "toPin": "pin-in"},
                    ],
                },
            )
            assert code == 200
            assert resp["data"]["ordered_ids"] == ["input", "aec", "gate", "output"]
            assert h1.loopback_service.m_is_enabled() is True

            assert (
                h1.request_json(
                    "PUT",
                    "/api/nodes/gate",
                    {
                        "preview": False,
                        "mode": NodeConfigMode.ADVANCED.value,
                        "params": {
                            GateParamKeys.THRESH: -35.0,
                            GateParamKeys.CLOSE_THRESH: -43.0,
                            GateParamKeys.FLOOR: -70.0,
                        },
                    },
                )[0]
                == 200
            )
        finally:
            h1.shutdown()

        # Boot second server instance pointing at same config dir to verify hydration
        h2 = M11GateApiHarness(cfg_dir, rec_dir)
        try:
            code_g, graph_resp = h2.request_json("GET", "/api/graph")
            assert code_g == 200
            assert graph_resp["data"]["ordered_ids"] == ["input", "aec", "gate", "output"]

            code_n, node_resp = h2.request_json("GET", "/api/nodes/gate")
            assert code_n == 200
            params = node_resp["data"]["params"]  # type: ignore[index]
            assert params[GateParamKeys.THRESH] == -35.0
            assert params[GateParamKeys.CLOSE_THRESH] == -43.0
            assert params[GateParamKeys.FLOOR] == -70.0
        finally:
            h2.shutdown()

    def test_ui_static_contracts_for_m11_gate_and_chain_order(self) -> None:
        """Verify mockup HTML & JS expose #node-aec before #node-gate, live badges, and canonical
        chain.
        """
        root = Path(__file__).resolve().parents[2]
        html = (root / "design" / "mockup" / "index.html").read_text(encoding="utf-8")
        js = (root / "design" / "mockup" / "mockup.js").read_text(encoding="utf-8")

        gate_idx = html.find('id="node-gate"')
        aec_idx = html.find('id="node-aec"')
        assert gate_idx != -1, "Missing #node-gate in index.html"
        assert aec_idx != -1, "Missing #node-aec in index.html"
        assert aec_idx < gate_idx, "#node-aec must appear before #node-gate in index.html"

        aec_tag_match = re.search(r'<div[^>]*id="node-aec"[^>]*>', html)
        assert aec_tag_match is not None, "Could not locate #node-aec opening div tag"
        assert "is-hidden" not in aec_tag_match.group(0), (
            "#node-aec must not have is-hidden by default"
        )

        assert 'id="stat-gate-badge"' in html, "Missing #stat-gate-badge in index.html"

        for token in (
            "CANONICAL_MAIN_CHAIN",
            "gate-live-close-marker",
            "gate-live-floor-marker",
            "gate-live-eff-open-marker",
            "gate-live-gr",
            "btn-gate-calibrate",
            "calibrateGateRoomFloor",
            "toggleKeepAecOnMonitor",
            "STANDBY (NO SPEAKER REF)",
            "aec-diag-howl",
            "Natural Broadcast (-18 dB)",
            "Clean Room (-40 dB)",
            "Hard Mute (-80 dB)",
            "input-mic-select",
            "handleInputMicChange",
        ):
            assert token in js, f"Missing JS token: {token}"

        assert 'id="btn-review-ab" href="review.html"' in html
        assert (
            'id="popup-review-btn"\n                    href="review.html"' in html
            or 'id="popup-review-btn" href="review.html"' in html
        )
        review_html = (root / "design" / "mockup" / "review.html").read_text(encoding="utf-8")
        review_js = (root / "design" / "mockup" / "review.js").read_text(encoding="utf-8")
        assert 'id="kpi-mic"' in review_html
        assert "input_device_name" in review_js

    def test_gate_calibrate_endpoint_runs_non_blocking_and_updates_thresholds(
        self,
        tmp_path: Path,
    ) -> None:
        """POST /api/nodes/gate/calibrate starts P95 calibration without blocking and persists new
        thresholds.
        """
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            assert h.stream_factory.last_stream is not None

            # Reject invalid calibration duration
            code_bad, _ = h.request_json(
                "POST", "/api/nodes/gate/calibrate", {"duration_ms": 100.0}
            )
            assert code_bad == 400
            code_bool, _ = h.request_json(
                "POST", "/api/nodes/gate/calibrate", {"duration_ms": True}
            )
            assert code_bool == 400

            t0 = time.monotonic()
            code_cal, cal_resp = h.request_json(
                "POST",
                "/api/nodes/gate/calibrate",
                {"duration_ms": 600.0},
            )
            elapsed_ms = (time.monotonic() - t0) * 1000.0
            assert code_cal == 200
            assert cal_resp["data"]["calibrating"] is True
            assert elapsed_ms < 200.0, (
                f"Calibration endpoint blocked caller for {elapsed_ms:.1f} ms"
            )

            # Feed ~850 ms of steady -50 dBFS 500 Hz room noise in 256-sample injections. Each
            # injection must be fully consumed before the next one: the input ring holds only
            # 4096 samples, so waiting for a single 128-sample block per 256-sample injection
            # lets a busy DSP worker build a backlog, overrun the ring and silently drop
            # calibration samples (leaving the default -48 dB threshold in place).
            amp = float(10.0 ** (-50.0 / 20.0)) * math.sqrt(2.0)
            engine_block = h.engine.m_get_config().m_get_buffer_size_samples()
            t_vec = np.arange(256, dtype=np.float32) / 48000.0
            noise_blk = (
                (amp * np.sin(2.0 * np.pi * 500.0 * t_vec)).astype(np.float32).reshape(256, 1)
            )
            blocks_per_injection = max(1, noise_blk.shape[0] // engine_block)
            start_blocks = h.engine.m_get_blocks_processed()
            for idx in range(160):
                before = h.engine.m_get_blocks_processed()
                h.stream_factory.last_stream.inject_samples(noise_blk)
                deadline = time.monotonic() + 2.0
                while (
                    h.engine.m_get_blocks_processed() < before + blocks_per_injection
                    and time.monotonic() < deadline
                ):
                    time.sleep(0.002)
                assert h.engine.m_get_blocks_processed() >= before + blocks_per_injection, (
                    f"DSP worker did not consume calibration injection {idx + 1} before the "
                    "deadline; ring overrun would invalidate the P95 result"
                )

            expected_blocks = start_blocks + 160 * blocks_per_injection
            deadline = time.monotonic() + 5.0
            while (
                h.engine.m_get_blocks_processed() < expected_blocks and time.monotonic() < deadline
            ):
                time.sleep(0.002)
            assert h.engine.m_get_blocks_processed() >= expected_blocks, (
                "DSP worker left injected calibration samples unprocessed"
            )

            code_g, node_resp = h.request_json("GET", "/api/nodes/gate")
            assert code_g == 200
            params = node_resp["data"]["params"]  # type: ignore[index]
            assert -46.5 <= float(params[GateParamKeys.THRESH]) <= -41.5
            assert -52.5 <= float(params[GateParamKeys.CLOSE_THRESH]) <= -45.5

            # Verify calibrated values were synced into state_store snapshot
            doc_gate = (
                h.state_store.m_get_document_snapshot()
                .m_get_nodes()[NodeIds.GATE]
                .m_get_params()
            )
            assert doc_gate[GateParamKeys.THRESH] == params[GateParamKeys.THRESH]
            assert doc_gate[GateParamKeys.CLOSE_THRESH] == params[GateParamKeys.CLOSE_THRESH]
        finally:
            h.shutdown()

    def test_gate_new_sidechain_and_auto_floor_params_via_api(self, tmp_path: Path) -> None:
        """PUT /api/nodes/gate validates sidechain bandpass, RMS window, and autoFloorMargin
        cleanly.
        """
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code_ok, resp_ok = h.request_json(
                "PUT",
                "/api/nodes/gate",
                {
                    "preview": False,
                    "mode": NodeConfigMode.ADVANCED.value,
                    "params": {
                        GateParamKeys.SIDECHAIN_ENABLED: True,
                        GateParamKeys.SIDECHAIN_HPF_HZ: 280.0,
                        GateParamKeys.SIDECHAIN_LPF_HZ: 4200.0,
                        GateParamKeys.RMS_WINDOW_MS: 20.0,
                        GateParamKeys.AUTO_FLOOR_MARGIN: False,
                    },
                },
            )
            assert code_ok == 200
            p = resp_ok["data"]["params"]  # type: ignore[index]
            assert p[GateParamKeys.SIDECHAIN_ENABLED] is True
            assert p[GateParamKeys.SIDECHAIN_HPF_HZ] == 280.0
            assert p[GateParamKeys.SIDECHAIN_LPF_HZ] == 4200.0
            assert p[GateParamKeys.RMS_WINDOW_MS] == 20.0
            assert p[GateParamKeys.AUTO_FLOOR_MARGIN] is False

            for bad_key, bad_val in (
                (GateParamKeys.SIDECHAIN_HPF_HZ, 10.0),
                (GateParamKeys.SIDECHAIN_LPF_HZ, 500.0),
                (GateParamKeys.RMS_WINDOW_MS, 100.0),
                (GateParamKeys.AUTO_FLOOR_MARGIN, "yes"),
            ):
                code_err, _ = h.request_json(
                    "PUT", "/api/nodes/gate", {"params": {bad_key: bad_val}}
                )
                assert code_err == 400, f"Expected 400 for {bad_key}={bad_val!r}"
        finally:
            h.shutdown()
