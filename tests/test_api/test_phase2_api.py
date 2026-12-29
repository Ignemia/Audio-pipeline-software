"""End-to-end live HTTP integration tests for Phase 2 REST API, PCM stream, and A/B Review."""

import http.client
import io
import urllib.request
import wave
from pathlib import Path

import numpy as np

from src.api import AudioStreamConstants
from src.audio import BrowserStreamConstants
from src.config import RuntimeEnvironmentMode, RuntimeEnvironmentPolicy
from src.dsp_core import NodeImplementationStatus, NodeMeta
from src.dsp_nodes.passthrough import PassthroughAudioNode
from tests.support.api_harness import ApiHarness


class TestPhase2LiveHttpApi:
    """End-to-end REST, PCM stream, and Dual-Track A/B recording tests."""

    def test_health_devices_state_global_and_error_guards(self, tmp_path: Path) -> None:
        """Verify health, device discovery, global updates, and HTTP error codes."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec", RuntimeEnvironmentMode.FULL_WORKSTATION)
        try:
            code, health = h.m_request_json("GET", "/api/health")
            assert code == 200 and health["success"] is True

            code, devs = h.m_request_json("GET", "/api/devices")
            assert code == 200 and len(devs["data"]["inputs"]) == 3
            code, devs_ref = h.m_request_json("POST", "/api/devices/refresh", {})
            assert code == 200 and devs_ref["success"] is True

            code, glob_ok = h.m_request_json(
                "PUT", "/api/global", {"buffer": 64, "input_device_index": 1}
            )
            assert code == 200
            assert glob_ok["data"]["engine_config"]["buffer_size"] == 64

            code, glob_bad = h.m_request_json("PUT", "/api/global", {"buffer": 999})
            assert code == 400 and glob_bad["success"] is False

            code, _ = h.m_request_json("POST", "/api/monitor", "{not-json")
            assert code == 400
            code, _ = h.m_request_json("DELETE", "/api/health")
            assert code == 405
            code, _ = h.m_request_json("GET", "/api/does-not-exist")
            assert code == 404
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_graph_rewire_cycle_guard_audition_nodes_and_monitor_stream(
        self, tmp_path: Path
    ) -> None:
        """Verify graph rewire, cycle guard, solo audition, and live f32le HTTP stream."""
        # ANC is locked until it is built; stand-ins keep its two-input routing covered.
        anc_ids = ("anc_input", "anc_filter")
        catalog = tuple(
            NodeMeta(anc_id, anc_id, NodeImplementationStatus.IMPLEMENTED) for anc_id in anc_ids
        )
        mode = RuntimeEnvironmentMode.FULL_WORKSTATION
        h = ApiHarness(
            tmp_path / "cfg",
            tmp_path / "rec",
            mode,
            env_policy=RuntimeEnvironmentPolicy(mode, catalog),
        )
        try:
            for anc_id in anc_ids:
                stand_in = PassthroughAudioNode(
                    anc_id, anc_id, implementation_status=NodeImplementationStatus.IMPLEMENTED
                )
                assert h.m_graph.m_register_node(stand_in).m_is_ok()
            anc_edges = [
                {"fromNode": "node-input", "toNode": "node-anc-filter", "toPin": "pin-in-main"},
                {"fromNode": "node-anc-input", "toNode": "node-anc-filter", "toPin": "pin-in-anc"},
                {"fromNode": "node-anc-filter", "toNode": "node-eq", "toPin": "pin-in"},
                {"fromNode": "node-eq", "toNode": "node-output", "toPin": "pin-in"},
            ]
            code, res = h.m_request_json("POST", "/api/graph/edges", {"edges": anc_edges})
            assert code == 200
            assert "anc_filter" in res["data"]["ordered_ids"]

            bad_edges = anc_edges + [
                {"fromNode": "node-eq", "toNode": "node-anc-filter", "toPin": "pin-in-main"}
            ]
            code, cyc = h.m_request_json("POST", "/api/graph/edges", {"edges": bad_edges})
            assert code == 400 and cyc["success"] is False

            code, aud = h.m_request_json("POST", "/api/audition", {"selected_node_ids": ["eq"]})
            assert code == 200 and aud["data"]["mode"] == "solo"
            code, _ = h.m_request_json(
                "POST", "/api/audition", {"selected_node_ids": ["ghost_node"]}
            )
            assert code == 404

            code, n_upd = h.m_request_json(
                "PUT", "/api/nodes/eq", {"bypassed": False, "params": {"trim": -6.0}}
            )
            assert code == 200 and n_upd["data"]["params"]["trim"] == -6.0

            code, mon = h.m_request_json("POST", "/api/monitor", {"enabled": True})
            assert code == 200 and mon["data"]["monitor_enabled"] is True
            assert h.m_stream_factory.m_last_stream is not None

            conn = http.client.HTTPConnection("127.0.0.1", h.m_port, timeout=5)
            conn.request("GET", AudioStreamConstants.ROUTE_MONITOR_STREAM)
            resp = conn.getresponse()
            assert resp.status == 200
            assert resp.getheader(BrowserStreamConstants.HEADER_SAMPLE_RATE) == "48000"
            assert resp.getheader(BrowserStreamConstants.HEADER_FORMAT) == "f32le"

            for blk in range(4):
                t = (np.arange(128, dtype=np.float32) + blk * 128) / 48000.0
                tone = (0.8 * np.sin(2.0 * np.pi * 440.0 * t)).astype(np.float32).reshape(128, 1)
                h.m_stream_factory.m_last_stream.m_inject_samples(tone)

            raw_chunk = resp.read(256 * 4)
            conn.close()
            assert len(raw_chunk) == 256 * 4
            samples = np.frombuffer(raw_chunk, dtype="<f4")
            assert float(np.max(np.abs(samples))) > 0.35

            code, tel = h.m_request_json("GET", "/api/telemetry/snapshot")
            assert code == 200 and "output_peak_dbfs" in tel["data"]

            code, mon_off = h.m_request_json("POST", "/api/monitor", {"enabled": False})
            assert code == 200 and mon_off["data"]["monitor_enabled"] is False
            assert h.m_request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            conn2 = http.client.HTTPConnection("127.0.0.1", h.m_port, timeout=5)
            conn2.request("GET", AudioStreamConstants.ROUTE_MONITOR_STREAM)
            resp2 = conn2.getresponse()
            assert resp2.status == 200
            for blk in range(4):
                t = (np.arange(128, dtype=np.float32) + blk * 128) / 48000.0
                tone = (0.5 * np.sin(2.0 * np.pi * 440.0 * t)).astype(np.float32).reshape(128, 1)
                h.m_stream_factory.m_last_stream.m_inject_samples(tone)
            raw2 = resp2.read(256 * 4)
            assert len(raw2) == 256 * 4
            assert float(np.max(np.abs(np.frombuffer(raw2, dtype="<f4")))) > 0.2
            assert h.m_request_json("POST", "/api/monitor", {"enabled": False})[0] == 200
            resp2.read()  # returns only when the server ends the stream
            assert resp2.isclosed()
            conn2.close()
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_dual_track_ab_recording_lifecycle_and_wav_serving(self, tmp_path: Path) -> None:
        """Verify recording start/stop lifecycle, RIFF WAV streaming, guards, and delete."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec", RuntimeEnvironmentMode.FULL_WORKSTATION)
        try:
            h.m_request_json("PUT", "/api/nodes/eq", {"params": {"outGain": -6.02}})
            h.m_request_json("POST", "/api/audition", {"selected_node_ids": ["eq"]})

            code, start = h.m_request_json("POST", "/api/recordings/start", {})
            assert code == 200
            assert h.m_stream_factory.m_last_stream is not None

            for blk in range(16):
                t = (np.arange(128, dtype=np.float32) + blk * 128) / 48000.0
                tone = (0.6 * np.sin(2.0 * np.pi * 440.0 * t)).astype(np.float32).reshape(128, 1)
                assert h.m_feed(tone)

            code, stop = h.m_request_json("POST", "/api/recordings/stop", {})
            assert code == 200
            manifest = stop["data"]
            rec_id = str(manifest["recording_id"])
            assert manifest["frame_count"] == 2048
            assert abs(float(manifest["rms_delta_db"]) - (-6.02)) < 0.15

            code, listed = h.m_request_json("GET", "/api/recordings")
            assert code == 200 and listed["data"]["count"] == 1

            tracks: dict[str, np.ndarray] = {}
            for track in ("raw", "processed"):
                url = f"http://127.0.0.1:{h.m_port}/api/recordings/{rec_id}/audio/{track}"
                with urllib.request.urlopen(url, timeout=5) as resp:
                    assert resp.status == 200
                    assert resp.headers.get("Content-Type") == "audio/wav"
                    wav_data = resp.read()
                    assert wav_data[:4] == b"RIFF"
                    with wave.open(io.BytesIO(wav_data), "rb") as wav_file:
                        frames = wav_file.readframes(wav_file.getnframes())
                    tracks[track] = np.frombuffer(frames, dtype="<i2").astype(np.float64)
            assert len(tracks["raw"]) == len(tracks["processed"]) == 2048
            levels = {name: float(np.sqrt(np.mean(data**2))) for name, data in tracks.items()}
            sine_rms = 0.6 * 32767.0 / np.sqrt(2.0)  # the fed tone as a 16 bit take
            assert abs(levels["raw"] - sine_rms) < 0.01 * sine_rms
            assert abs(20.0 * np.log10(levels["processed"] / levels["raw"]) - (-6.02)) < 0.15

            code, _ = h.m_request_json("GET", f"/api/recordings/{rec_id}/audio/evil")
            assert code == 404
            code, _ = h.m_request_json("DELETE", "/api/recordings/..bad..")
            assert code == 400
            code, _ = h.m_request_json("DELETE", "/api/recordings/rec_nonexistent_999")
            assert code == 404

            code, deleted = h.m_request_json("DELETE", f"/api/recordings/{rec_id}")
            assert code == 200 and deleted["data"]["deleted_id"] == rec_id
            code, listed2 = h.m_request_json("GET", "/api/recordings")
            assert code == 200 and listed2["data"]["count"] == 0
        except Exception:
            raise
        finally:
            h.m_shutdown()
