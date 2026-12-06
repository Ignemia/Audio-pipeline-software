"""End-to-end HTTP integration tests for M09 I/O Conditioning, WASAPI Loopback API, and AEC."""

import json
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
from src.audio.devices import DeviceDiscoveryService
from src.audio.engine import AudioEngineConfig, AudioEngineService
from src.audio.loopback import (
    ILoopbackStream,
    ILoopbackStreamFactory,
    LoopbackDeviceInfo,
    LoopbackReferenceService,
    WasapiLoopbackConstants,
)
from src.audio.recorder import DualTrackRecorderService
from src.config.environment import (
    EnvironmentJsonKeys,
    RuntimeEnvironmentMode,
    RuntimeEnvironmentPolicy,
)
from src.config.schema import SettingsJsonKeys, UserSettingsDocument
from src.config.state_store import PipelineStateStoreService, SettingsRuntimeHydrator
from src.config.storage import LocalJsonSettingsRepository
from src.dsp_core import NodeConfigMode, NodeIds, ServiceResult
from src.dsp_graph import AudioPipelineService, AuditionMode, GraphConstants
from src.dsp_nodes.aec import AecDelayMode, AecParamKeys, EchoCancellationNode
from src.dsp_nodes.io_common import IoNodeParamKeys
from src.visualizer.telemetry import TelemetryCollectorService
from tests.test_audio.test_devices import MockAudioBackendProvider
from tests.test_audio.test_engine import MockAudioStreamFactory


class ApiMockLoopbackStream(ILoopbackStream):
    """Minimal silent loopback stream for isolated API server integration tests."""

    def start(self) -> bool:
        """Start mock loopback capture."""
        return True

    def stop(self) -> bool:
        """Stop mock loopback capture."""
        return True

    def close(self) -> bool:
        """Release mock loopback stream."""
        return True

    def get_native_sample_rate(self) -> int:
        """Return nominal 48 kHz sample rate."""
        return 48000

    def read_packet_frames(self, max_frames: int) -> tuple[np.ndarray, bool]:
        """Return empty packet to avoid blocking worker loop."""
        _ = max_frames
        return (np.zeros(0, dtype=np.float32), True)


class ApiMockLoopbackFactory(ILoopbackStreamFactory):
    """Deterministic loopback endpoint factory yielding two playback render targets."""

    def __init__(self) -> None:
        self._stream: ApiMockLoopbackStream = ApiMockLoopbackStream()

    def list_render_devices(self) -> list[LoopbackDeviceInfo]:
        """Return deterministic playback devices."""
        return [
            LoopbackDeviceInfo(
                endpoint_id="{mock-render-spk}",
                name="Mock Desk Speakers",
                sample_rate=48000,
                channels=2,
                is_default=True,
            ),
            LoopbackDeviceInfo(
                endpoint_id="{mock-render-usb}",
                name="Mock Studio Interface",
                sample_rate=48000,
                channels=2,
                is_default=False,
            ),
        ]

    def open_loopback(self, endpoint_id: str) -> ServiceResult[ILoopbackStream]:
        """Return deterministic mock loopback stream."""
        _ = endpoint_id
        return ServiceResult.s_Ok(self._stream, "Opened")


class M09ApiHarness:
    """In-process persistent HTTP server booted in IMPLEMENTED_ONLY mode with M09 loopback."""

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
        self.state_store.initialize()
        self.hydrator = SettingsRuntimeHydrator(
            discovery=self.discovery,
            graph=self.graph,
            pipeline=self.pipeline,
            engine=self.engine,
            env_policy=self.env_policy,
        )
        self.hydrator.hydrate_runtime(self.state_store.get_document_snapshot())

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
        body: dict[str, Any] | None = None,
    ) -> tuple[int, dict[str, Any]]:
        """Issue JSON HTTP request against local harness server."""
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

    def shutdown(self) -> bool:
        """Stop recorder, audio engine, loopback, state store, and HTTP server cleanly."""
        if self.recorder.is_recording():
            self.recorder.stop_recording()
        self.engine.stop()
        self.loopback_service.stop()
        self.state_store.shutdown()
        self.server.stop()
        return True


class TestM09IoAndAecApi:
    """Integration coverage for M09 loopback REST API, optional AEC wiring, and I/O conditioning."""

    def test_devices_and_loopback_endpoint_and_state(self, tmp_path: Path) -> None:
        """GET /api/devices exposes playback_outputs; POST /api/audio/loopback switches/validates.
        """
        h = M09ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, devs = h.request_json("GET", "/api/devices")
            assert code == 200
            outputs = devs["data"][ApiResponseKeys.PLAYBACK_OUTPUTS]  # type: ignore[index]
            assert isinstance(outputs, list) and len(outputs) == 2
            assert outputs[0][WasapiLoopbackConstants.KEY_ID] == "{mock-render-spk}"

            code_st, st0 = h.request_json("GET", "/api/state")
            assert code_st == 200
            lb0 = st0["data"][ApiResponseKeys.LOOPBACK]  # type: ignore[index]
            assert lb0[WasapiLoopbackConstants.KEY_ENABLED] is False

            # Enable specific playback endpoint
            code_lb, lb_resp = h.request_json(
                "POST",
                "/api/audio/loopback",
                {ApiResponseKeys.DEVICE_ID: "{mock-render-usb}", SettingsJsonKeys.ENABLED: True},
            )
            assert code_lb == 200
            assert lb_resp["data"][WasapiLoopbackConstants.KEY_ENABLED] is True
            assert lb_resp["data"][WasapiLoopbackConstants.KEY_ID] == "{mock-render-usb}"

            # Invalid device_id type returns HTTP 400
            code_bad, _ = h.request_json(
                "POST",
                "/api/audio/loopback",
                {ApiResponseKeys.DEVICE_ID: 123, SettingsJsonKeys.ENABLED: True},
            )
            assert code_bad == 400

            # Disable loopback again
            code_off, off_resp = h.request_json(
                "POST",
                "/api/audio/loopback",
                {ApiResponseKeys.DEVICE_ID: "default", SettingsJsonKeys.ENABLED: False},
            )
            assert code_off == 200
            assert off_resp["data"][WasapiLoopbackConstants.KEY_ENABLED] is False
        finally:
            h.shutdown()

    def test_test_env_unlocks_optional_aec_hidden_by_default_and_supports_rewire_and_solo(
        self,
        tmp_path: Path,
    ) -> None:
        """Fresh --test-env boot has input->aec->gate->output, supports removing/re-splicing AEC,
        solo,
        and preview.
        """
        h = M09ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            _, st0 = h.request_json("GET", "/api/state")
            active0 = st0["data"]["settings"]["graph"]["active_nodes"]  # type: ignore[index]
            env = st0["data"][ApiResponseKeys.ENVIRONMENT]  # type: ignore[index]
            assert active0 == ["input", "aec", "gate", "comp", "limiter", "output"]
            assert env[EnvironmentJsonKeys.IMPLEMENTED_NODES] == [
                "input",
                "aec",
                "gate",
                "comp",
                "limiter",
                "output",
            ]
            assert h.engine.is_loopback_armed() is True

            # Remove AEC -> loopback stops
            code_rem, rem_resp = h.request_json(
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
            assert code_rem == 200
            assert rem_resp["data"]["ordered_ids"] == ["input", "gate", "output"]
            assert h.loopback_service.is_enabled() is False

            # Re-splice AEC upstream of gate -> loopback automatically enabled
            code_wire, wire_resp = h.request_json(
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
            assert code_wire == 200
            assert wire_resp["data"]["ordered_ids"] == ["input", "aec", "gate", "output"]

            # Wiring AEC active automatically enables speaker loopback when cancelSpeakerLoop=True
            assert h.loopback_service.is_enabled() is True

            # Solo auditioning AEC should build subchain [input, aec]
            code_aud, aud_resp = h.request_json(
                "POST",
                "/api/audition",
                {"selected_node_ids": [NodeIds.AEC]},
            )
            assert code_aud == 200
            assert aud_resp["data"]["mode"] == AuditionMode.SOLO_NODE.value
            assert aud_resp["data"]["selected_node_ids"] == [NodeIds.AEC]
            assert aud_resp["data"]["label"] == "Solo (input -> aec)"

            # Live preview + invalid rollback on AEC & I/O nodes
            code_ok, upd_aec = h.request_json(
                "PUT",
                "/api/nodes/aec",
                {
                    "preview": True,
                    "params": {
                        AecParamKeys.AEC_STRENGTH: 82.0,
                        AecParamKeys.DEREVERB_ENABLED: True,
                        AecParamKeys.DEREVERB_STRENGTH: 60.0,
                        AecParamKeys.DELAY_MODE: AecDelayMode.MANUAL.value,
                        AecParamKeys.MANUAL_DELAY_MS: 55.0,
                    },
                },
            )
            assert code_ok == 200
            assert upd_aec["data"]["params"][AecParamKeys.AEC_STRENGTH] == 82.0
            assert h.state_store.get_sync_status().is_dirty() is False

            code_err, _ = h.request_json(
                "PUT",
                "/api/nodes/aec",
                {"params": {AecParamKeys.TAIL_MS: 9999.0}},
            )
            assert code_err == 400
            _, cur_aec = h.request_json("GET", "/api/nodes/aec")
            assert cur_aec["data"]["params"][AecParamKeys.AEC_STRENGTH] == 82.0

            # Output cap preview & invalid rollback
            assert (
                h.request_json(
                    "PUT",
                    "/api/nodes/output",
                    {"preview": True, "params": {IoNodeParamKeys.OUTPUT_CAP: -12.0}},
                )[0]
                == 200
            )
            assert (
                h.request_json(
                    "PUT",
                    "/api/nodes/output",
                    {"params": {IoNodeParamKeys.OUTPUT_CAP: 3.0}},
                )[0]
                == 400
            )
            _, cur_out = h.request_json("GET", "/api/nodes/output")
            assert cur_out["data"]["params"][IoNodeParamKeys.OUTPUT_CAP] == -12.0
        finally:
            h.shutdown()

    def test_settings_roundtrip_hydrates_aec_and_io_params(self, tmp_path: Path) -> None:
        """Persisted AEC + MicInput + VirtualOutput settings survive reload & runtime hydration."""
        h = M09ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert (
                h.request_json(
                    "POST",
                    "/api/graph/edges",
                    {
                        "active_nodes": ["input", "aec", "output"],
                        "edges": [
                            {"fromNode": "node-input", "toNode": "node-aec", "toPin": "pin-in"},
                            {"fromNode": "node-aec", "toNode": "node-output", "toPin": "pin-in"},
                        ],
                    },
                )[0]
                == 200
            )
            assert (
                h.request_json(
                    "PUT",
                    "/api/nodes/input",
                    {
                        "preview": False,
                        "params": {
                            IoNodeParamKeys.TRIM: 4.5,
                            IoNodeParamKeys.DC_BLOCK: False,
                            IoNodeParamKeys.PHASE_INVERT: True,
                            IoNodeParamKeys.GAIN_SMOOTH_MS: 8.5,
                        },
                    },
                )[0]
                == 200
            )
            assert (
                h.request_json(
                    "PUT",
                    "/api/nodes/output",
                    {
                        "preview": False,
                        "params": {
                            IoNodeParamKeys.GAIN: -2.0,
                            IoNodeParamKeys.OUTPUT_CAP: -6.0,
                            IoNodeParamKeys.GAIN_SMOOTH_MS: 10.0,
                        },
                    },
                )[0]
                == 200
            )
            assert (
                h.request_json(
                    "PUT",
                    "/api/nodes/aec",
                    {
                        "preview": False,
                        "mode": NodeConfigMode.ADVANCED.value,
                        "params": {
                            AecParamKeys.CANCEL_SPEAKER_LOOP: True,
                            AecParamKeys.REF_DEVICE: "{mock-render-usb}",
                            AecParamKeys.AEC_STRENGTH: 90.0,
                            AecParamKeys.TAIL_MS: 192.0,
                            AecParamKeys.DEREVERB_ENABLED: True,
                            AecParamKeys.ROOM_RT60_MS: 700.0,
                        },
                    },
                )[0]
                == 200
            )

            doc_res = UserSettingsDocument.from_dict(h.state_store.get_state_dict(), strict=True)
            doc = doc_res.m_get_data()
            assert doc_res.m_is_ok() and doc is not None
            assert h.hydrator.hydrate_runtime(doc, preserve_monitor=True).m_is_ok()

            in_node: Any = h.graph.m_get_node(GraphConstants.INPUT_NODE_ID).m_get_data()
            out_node = h.graph.m_get_node(GraphConstants.OUTPUT_NODE_ID).m_get_data()
            aec_node = h.graph.m_get_node(NodeIds.AEC).m_get_data()
            assert in_node is not None and out_node is not None and aec_node is not None

            assert in_node.m_get_all_parameters()[IoNodeParamKeys.TRIM] == 4.5
            assert in_node.m_get_all_parameters()[IoNodeParamKeys.DC_BLOCK] is False
            assert in_node.m_get_all_parameters()[IoNodeParamKeys.PHASE_INVERT] is True
            assert in_node.m_get_all_parameters()[IoNodeParamKeys.GAIN_SMOOTH_MS] == 8.5

            assert out_node.m_get_all_parameters()[IoNodeParamKeys.GAIN] == -2.0
            assert out_node.m_get_all_parameters()[IoNodeParamKeys.OUTPUT_CAP] == -6.0
            assert out_node.m_get_all_parameters()[IoNodeParamKeys.GAIN_SMOOTH_MS] == 10.0

            aec_params = aec_node.m_get_all_parameters()
            assert aec_params[AecParamKeys.REF_DEVICE] == "{mock-render-usb}"
            assert aec_params[AecParamKeys.TAIL_MS] == 192.0
            assert aec_params[AecParamKeys.DEREVERB_ENABLED] is True
            assert (
                h.loopback_service.get_status_dict()[WasapiLoopbackConstants.KEY_ID]
                == "{mock-render-usb}"
            )
            assert h.loopback_service.is_enabled() is True
            time.sleep(0.08)
        finally:
            h.shutdown()

    def test_ui_static_contracts_for_m09_aec_and_live_toggles(self) -> None:
        """Verify mockup HTML & JS expose #node-aec, echo burst player, and live toggle hooks."""
        root = Path(__file__).resolve().parents[2]
        html = (root / "design" / "mockup" / "index.html").read_text(encoding="utf-8")
        js = (root / "design" / "mockup" / "mockup.js").read_text(encoding="utf-8")

        for token in ('id="node-aec"', 'id="mon-btn-aec"', 'id="stat-aec-erle"'):
            assert token in html, f"Missing HTML token: {token}"

        for token in (
            "class AecEchoTestBurstPlayer",
            "function applyPopupToggle(",
            "syncLoopbackDevice(",
            "cancelSpeakerLoop",
            "dereverbEnabled",
            "gainSmoothMs",
            "btn-aec-echo-burst",
            "MonitorRingProcessor",
            "handleAecStrengthInput(",
        ):
            assert token in js, f"Missing JS token: {token}"

    def test_basic_mode_zero_strength_overrides_stale_adv_keys_and_bypasses_cleanly(
        self, tmp_path: Path
    ) -> None:
        """Basic mode aecStrength=0 must win over stale Advanced keys and stop loopback + pass audio
        clean.
        """
        h = M09ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert (
                h.request_json(
                    "POST",
                    "/api/graph/edges",
                    {
                        "edges": [
                            {"source_id": "input", "target_id": "aec"},
                            {"source_id": "aec", "target_id": "output"},
                        ],
                        "active_nodes": ["input", "aec", "output"],
                    },
                )[0]
                == 200
            )
            assert h.loopback_service.is_enabled() is True

            stale_payload = {
                "bypassed": False,
                "mode": "basic",
                "preview": True,
                "params": {
                    AecParamKeys.CANCEL_SPEAKER_LOOP: True,
                    AecParamKeys.AEC_STRENGTH: 0.0,
                    AecParamKeys.STEP_SIZE: 0.45,
                    AecParamKeys.DTD_SENSITIVITY: 0.55,
                    AecParamKeys.RES_DEPTH_DB: 18.0,
                    AecParamKeys.DEREVERB_ENABLED: False,
                    AecParamKeys.DEREVERB_STRENGTH: 0.0,
                },
            }
            code, resp = h.request_json("PUT", "/api/nodes/aec", stale_payload)
            assert code == 200 and resp["success"] is True

            aec_node = h.graph.m_get_node(NodeIds.AEC).m_get_data()
            assert isinstance(aec_node, EchoCancellationNode)
            assert aec_node.m_is_aec_effective() is False
            assert aec_node.m_is_loopback_required() is False
            assert float(str(aec_node.m_get_all_parameters()[AecParamKeys.RES_DEPTH_DB])) == 0.0
            assert h.loopback_service.is_enabled() is False

            t = np.arange(128, dtype=np.float32) / 48000.0
            sig = (0.3 * np.sin(2.0 * np.pi * 440.0 * t)).astype(np.float32)
            out = h.pipeline.m_process_block(sig, far_end_reference=sig, ref_has_signal=True)
            in_node: Any = h.graph.m_get_node(GraphConstants.INPUT_NODE_ID).m_get_data()
            assert in_node is not None
            np.testing.assert_allclose(
                out.m_get_master_buffer(),
                in_node.m_get_last_output_buffer()[:128],
                atol=1e-7,
            )
        finally:
            h.shutdown()

    def test_engine_reconfigure_and_restart_preserves_armed_loopback(self, tmp_path: Path) -> None:
        """Changing global buffer size or restarting engine must re-arm WASAPI loopback when AEC
        needs
        it.
        """
        h = M09ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert (
                h.request_json(
                    "POST",
                    "/api/graph/edges",
                    {
                        "edges": [
                            {"source_id": "input", "target_id": "aec"},
                            {"source_id": "aec", "target_id": "output"},
                        ],
                        "active_nodes": ["input", "aec", "output"],
                    },
                )[0]
                == 200
            )
            assert h.loopback_service.is_enabled() is True

            # Start engine via monitor endpoint
            assert h.request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            assert h.engine.is_running() is True
            assert h.loopback_service.is_enabled() is True

            # Reconfigure buffer size while running (calls engine.stop() -> start())
            assert h.request_json("PUT", "/api/global", {"buffer": 256})[0] == 200
            assert h.engine.is_running() is True
            assert h.loopback_service.is_enabled() is True

            # Explicit stop then start must also re-arm loopback cleanly
            assert h.engine.stop().m_is_ok()
            assert h.loopback_service.is_enabled() is False
            assert h.engine.start().m_is_ok()
            assert h.loopback_service.is_enabled() is True
        finally:
            h.shutdown()

    def test_aec_telemetry_exposes_idle_no_ref_state_and_howl_metric(self, tmp_path: Path) -> None:
        """Telemetry snapshot reports IDLE_NO_REF and howl_bins_suppressed=0 when speaker loopback
        is
        silent.
        """
        h = M09ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            assert h.stream_factory.last_stream is not None

            blk = np.zeros((128, 1), dtype=np.float32)
            for _ in range(4):
                before = h.engine.get_blocks_processed()
                h.stream_factory.last_stream.inject_samples(blk)
                deadline = time.monotonic() + 2.0
                while h.engine.get_blocks_processed() < before + 1 and time.monotonic() < deadline:
                    time.sleep(0.005)

            code_t, snap = h.request_json("GET", "/api/telemetry/snapshot")
            assert code_t == 200
            aec_cm = snap["data"]["node_metrics"]["aec"]["custom_metrics"]  # type: ignore[index]
            assert aec_cm["aec_state"] == "IDLE_NO_REF"
            assert aec_cm["howl_bins_suppressed"] == 0
        finally:
            h.shutdown()
