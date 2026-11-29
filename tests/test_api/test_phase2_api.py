"""End-to-end live HTTP integration and black-box tests for Phase 2 REST API, PCM stream, and A/B Review."""

import http.client
import json
from pathlib import Path
import socket
import time
import urllib.error
import urllib.request
import numpy as np

from main import DefaultPipelineCatalog
from src.api.audio_stream import AudioStreamConstants, BrowserAudioStreamService
from src.api.controllers import (
    DeviceController,
    EngineControlController,
    GraphController,
    HealthController,
    RecordingController,
    TelemetryController,
)
from src.api.routes import ApiRouter
from src.api.server import HttpControlServerService
from src.audio.devices import DeviceDiscoveryService
from src.audio.engine import AudioEngineConfig, AudioEngineService
from src.audio.recorder import DualTrackRecorderService
from src.dsp.pipeline import AudioPipelineService
from src.visualizer.telemetry import TelemetryCollectorService
from tests.test_audio.test_devices import MockAudioBackendProvider
from tests.test_audio.test_engine import MockAudioStreamFactory


class LiveApiHarness:
    """In-process live HTTP test harness backed by hardware-free mocks."""

    def __init__(self, tmp_path: Path) -> None:
        self.discovery = DeviceDiscoveryService(backend=MockAudioBackendProvider())
        self.graph = DefaultPipelineCatalog.build_default_graph()
        self.pipeline = AudioPipelineService(graph_service=self.graph)
        self.telemetry = TelemetryCollectorService()
        self.browser_stream = BrowserAudioStreamService(chunk_frames=256)
        self.recorder = DualTrackRecorderService(storage_dir=tmp_path)
        self.stream_factory = MockAudioStreamFactory()
        self.engine = AudioEngineService(
            pipeline=self.pipeline,
            telemetry=self.telemetry,
            browser_stream=self.browser_stream,
            recorder=self.recorder,
            stream_factory=self.stream_factory,
            config=AudioEngineConfig(input_device_index=1),
        )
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
            self.engine, self.discovery, self.pipeline, self.recorder, self.browser_stream
        ).register_routes(self.router)
        GraphController(self.graph, self.pipeline).register_routes(self.router)
        TelemetryController(self.telemetry).register_routes(self.router)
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
        return True


class TestPhase2LiveHttpApi:
    """End-to-end REST, PCM stream, Dual-Track A/B recording, and static GUI asset tests."""

    def test_health_devices_state_global_and_error_guards(self, tmp_path: Path) -> None:
        h = LiveApiHarness(tmp_path)
        try:
            # GET /api/health
            code, health = h.request_json("GET", "/api/health")
            assert code == 200 and health["success"] is True

            # GET /api/devices & POST /api/devices/refresh
            code, devs = h.request_json("GET", "/api/devices")
            assert code == 200 and len(devs["data"]["inputs"]) == 3  # type: ignore[index]
            code, devs_ref = h.request_json("POST", "/api/devices/refresh", {})
            assert code == 200 and devs_ref["success"] is True

            # PUT /api/global valid (64 samples) and invalid (999 -> 400)
            code, glob_ok = h.request_json("PUT", "/api/global", {"buffer": 64, "input_device_index": 1})
            assert code == 200
            assert glob_ok["data"]["engine_config"]["buffer_size"] == 64  # type: ignore[index]

            code, glob_bad = h.request_json("PUT", "/api/global", {"buffer": 999})
            assert code == 400 and glob_bad["success"] is False

            # Malformed JSON -> 400, wrong HTTP verb -> 405, unknown endpoint -> 404
            code, _ = h.request_json("POST", "/api/monitor", "{not-json")
            assert code == 400
            code, _ = h.request_json("DELETE", "/api/health")
            assert code == 405
            code, _ = h.request_json("GET", "/api/does-not-exist")
            assert code == 404

            # Static review.html and review.js served with 200 OK
            with urllib.request.urlopen(f"http://127.0.0.1:{h.port}/review.html", timeout=5) as r_html:
                assert r_html.status == 200
                assert b"Side-by-Side A/B Filter Review" in r_html.read()
            with urllib.request.urlopen(f"http://127.0.0.1:{h.port}/review.js", timeout=5) as r_js:
                assert r_js.status == 200
                assert b"SideBySideReviewController" in r_js.read()
        finally:
            h.shutdown()

    def test_graph_rewire_cycle_guard_audition_nodes_and_monitor_stream(self, tmp_path: Path) -> None:
        h = LiveApiHarness(tmp_path)
        try:
            # Valid DAG rewire including optional ANC nodes
            anc_edges = [
                {"fromNode": "node-input", "toNode": "node-anc-filter", "toPin": "pin-in-main"},
                {"fromNode": "node-anc-input", "toNode": "node-anc-filter", "toPin": "pin-in-anc"},
                {"fromNode": "node-anc-filter", "toNode": "node-eq", "toPin": "pin-in"},
                {"fromNode": "node-eq", "toNode": "node-output", "toPin": "pin-in"},
            ]
            code, res = h.request_json("POST", "/api/graph/edges", {"edges": anc_edges})
            assert code == 200
            assert "anc_filter" in res["data"]["ordered_ids"]  # type: ignore[index]

            # Feedback cycle rejected with 400
            bad_edges = anc_edges + [{"fromNode": "node-eq", "toNode": "node-anc-filter", "toPin": "pin-in-main"}]
            code, cyc = h.request_json("POST", "/api/graph/edges", {"edges": bad_edges})
            assert code == 400 and cyc["success"] is False

            # Audition Solo EQ & unknown node 404
            code, aud = h.request_json("POST", "/api/audition", {"selected_node_ids": ["eq"]})
            assert code == 200 and aud["data"]["mode"] == "solo"  # type: ignore[index]
            code, aud_bad = h.request_json("POST", "/api/audition", {"selected_node_ids": ["ghost_node"]})
            assert code == 404

            # Update node parameter & verify
            code, n_upd = h.request_json("PUT", "/api/nodes/eq", {"bypassed": False, "params": {"trim": -6.0}})
            assert code == 200 and n_upd["data"]["params"]["trim"] == -6.0  # type: ignore[index]

            # Enable browser monitor & consume live f32le PCM bytes from GET /api/audio/monitor/stream
            code, mon = h.request_json("POST", "/api/monitor", {"enabled": True})
            assert code == 200 and mon["data"]["monitor_enabled"] is True  # type: ignore[index]
            assert h.stream_factory.last_stream is not None

            conn = http.client.HTTPConnection("127.0.0.1", h.port, timeout=5)
            conn.request("GET", AudioStreamConstants.ROUTE_MONITOR_STREAM)
            resp = conn.getresponse()
            assert resp.status == 200
            assert resp.getheader(AudioStreamConstants.HEADER_SAMPLE_RATE) == "48000"
            assert resp.getheader(AudioStreamConstants.HEADER_FORMAT) == "f32le"

            # Inject live 440 Hz vocal test sine frames (0.8 amplitude; EQ solo has -6.0 dB trim -> ~0.4009)
            for blk in range(4):
                t = (np.arange(128, dtype=np.float32) + blk * 128) / 48000.0
                tone = (0.8 * np.sin(2.0 * np.pi * 440.0 * t)).astype(np.float32).reshape(128, 1)
                h.stream_factory.last_stream.inject_samples(tone)

            raw_chunk = resp.read(256 * 4)
            conn.close()
            assert len(raw_chunk) == 256 * 4
            samples = np.frombuffer(raw_chunk, dtype="<f4")
            assert float(np.max(np.abs(samples))) > 0.35

            # Telemetry snapshot available
            code, tel = h.request_json("GET", "/api/telemetry/snapshot")
            assert code == 200 and "output_peak_dbfs" in tel["data"]  # type: ignore[operator]

            # Toggle Monitor OFF -> active stream listener terminates cleanly (active_clients == 0)
            code, mon_off = h.request_json("POST", "/api/monitor", {"enabled": False})
            assert code == 200 and mon_off["data"]["monitor_enabled"] is False  # type: ignore[index]
            assert h.request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            conn2 = http.client.HTTPConnection("127.0.0.1", h.port, timeout=5)
            conn2.request("GET", AudioStreamConstants.ROUTE_MONITOR_STREAM)
            resp2 = conn2.getresponse()
            assert resp2.status == 200
            for blk in range(4):
                t = (np.arange(128, dtype=np.float32) + blk * 128) / 48000.0
                tone = (0.5 * np.sin(2.0 * np.pi * 440.0 * t)).astype(np.float32).reshape(128, 1)
                h.stream_factory.last_stream.inject_samples(tone)
            raw2 = resp2.read(256 * 4)
            assert len(raw2) == 256 * 4
            assert float(np.max(np.abs(np.frombuffer(raw2, dtype="<f4")))) > 0.2
            # Disabling monitoring terminates stream thread cleanly without client hanging
            assert h.request_json("POST", "/api/monitor", {"enabled": False})[0] == 200
            deadline = time.monotonic() + 2.0
            while h.browser_stream.get_active_clients() > 0 and time.monotonic() < deadline:
                time.sleep(0.01)
            conn2.close()
            assert h.browser_stream.get_active_clients() == 0
        finally:
            h.shutdown()

    def test_dual_track_ab_recording_lifecycle_and_wav_serving(self, tmp_path: Path) -> None:
        h = LiveApiHarness(tmp_path)
        try:
            # Configure EQ trim to -6.02 dB and solo EQ
            h.request_json("PUT", "/api/nodes/eq", {"params": {"trim": -6.02}})
            h.request_json("POST", "/api/audition", {"selected_node_ids": ["eq"]})

            # Start recording -> automatically starts engine & mutes live browser monitor
            code, start = h.request_json("POST", "/api/recordings/start", {})
            assert code == 200
            assert start["data"]["monitor_muted_for_recording"] is True  # type: ignore[index]
            assert h.browser_stream.is_muted_for_recording() is True
            assert h.stream_factory.last_stream is not None

            # Inject 16 blocks (2048 samples) of 440 Hz AC sine wave
            for blk in range(16):
                t = (np.arange(128, dtype=np.float32) + blk * 128) / 48000.0
                tone = (0.6 * np.sin(2.0 * np.pi * 440.0 * t)).astype(np.float32).reshape(128, 1)
                h.stream_factory.last_stream.inject_samples(tone)
            deadline = time.monotonic() + 2.0
            while h.engine.get_blocks_processed() < 16 and time.monotonic() < deadline:
                time.sleep(0.005)
            time.sleep(0.03)

            # Stop recording -> releases monitor mute & returns manifest
            code, stop = h.request_json("POST", "/api/recordings/stop", {})
            assert code == 200
            assert h.browser_stream.is_muted_for_recording() is False
            manifest = stop["data"]
            rec_id = str(manifest["recording_id"])  # type: ignore[index]
            assert manifest["frame_count"] == 2048  # type: ignore[index]
            assert abs(float(manifest["rms_delta_db"]) - (-6.02)) < 0.15  # type: ignore[index]

            # List recordings
            code, listed = h.request_json("GET", "/api/recordings")
            assert code == 200 and listed["data"]["count"] == 1  # type: ignore[index]

            # Fetch both raw & processed WAV tracks with valid RIFF header
            for track in ("raw", "processed"):
                url = f"http://127.0.0.1:{h.port}/api/recordings/{rec_id}/audio/{track}"
                with urllib.request.urlopen(url, timeout=5) as resp:
                    assert resp.status == 200
                    assert resp.headers.get("Content-Type") == "audio/wav"
                    wav_data = resp.read()
                    assert wav_data[:4] == b"RIFF"

            # Path traversal / invalid track / nonexistent ID guards
            code, _ = h.request_json("GET", f"/api/recordings/{rec_id}/audio/evil")
            assert code == 404
            code, _ = h.request_json("DELETE", "/api/recordings/..bad..")
            assert code == 400
            code, _ = h.request_json("DELETE", "/api/recordings/rec_nonexistent_999")
            assert code == 404

            # Delete recording cleanly
            code, deleted = h.request_json("DELETE", f"/api/recordings/{rec_id}")
            assert code == 200 and deleted["data"]["deleted_id"] == rec_id  # type: ignore[index]
            code, listed2 = h.request_json("GET", "/api/recordings")
            assert code == 200 and listed2["data"]["count"] == 0  # type: ignore[index]
        finally:
            h.shutdown()
