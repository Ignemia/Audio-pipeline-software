"""Milestone 11 optionality rewiring, static UI contracts, & non-blocking calibration."""

import math
import re
import time
from pathlib import Path

import numpy as np

from src.dsp_core import NodeConfigMode, NodeIds
from src.dsp_nodes.gate import GateParamKeys
from tests.support.m11_gate_api_harness import M11GateApiHarness


class TestM11GateRewireAndCalibrateApi:
    """Optionality rewiring, static UI assertions, and async P95 calibration endpoint tests."""

    def test_optionality_rewiring_and_settings_restart_hydration(self, tmp_path: Path) -> None:
        """Remove gate/aec, re-add both, and verify settings persist across restart."""
        cfg_dir = tmp_path / "cfg"
        rec_dir = tmp_path / "rec"
        h1 = M11GateApiHarness(cfg_dir, rec_dir)
        try:
            code, resp = h1.m_request_json(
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

            code, resp = h1.m_request_json(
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
            assert h1.m_loopback_service.m_is_enabled() is False

            code, resp = h1.m_request_json(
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

            code, resp = h1.m_request_json(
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
            assert h1.m_loopback_service.m_is_enabled() is True

            assert (
                h1.m_request_json(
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
        except Exception:
            raise
        finally:
            h1.m_shutdown()

        h2 = M11GateApiHarness(cfg_dir, rec_dir)
        try:
            code_g, graph_resp = h2.m_request_json("GET", "/api/graph")
            assert code_g == 200
            assert graph_resp["data"]["ordered_ids"] == ["input", "aec", "gate", "output"]

            code_n, node_resp = h2.m_request_json("GET", "/api/nodes/gate")
            assert code_n == 200
            params = node_resp["data"]["params"]
            assert params[GateParamKeys.THRESH] == -35.0
            assert params[GateParamKeys.CLOSE_THRESH] == -43.0
            assert params[GateParamKeys.FLOOR] == -70.0
        except Exception:
            raise
        finally:
            h2.m_shutdown()

    def test_ui_static_contracts_for_m11_gate_and_chain_order(self) -> None:
        """Verify mockup HTML & JS expose #node-aec before #node-gate and live badges."""
        try:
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
        except Exception:
            raise
        finally:
            pass

    def test_gate_calibrate_endpoint_runs_non_blocking_and_updates_thresholds(
        self,
        tmp_path: Path,
    ) -> None:
        """POST /api/nodes/gate/calibrate runs async and persists P95 thresholds."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.m_request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            assert h.m_stream_factory.m_last_stream is not None

            code_bad, _ = h.m_request_json(
                "POST", "/api/nodes/gate/calibrate", {"duration_ms": 100.0}
            )
            assert code_bad == 400
            code_bool, _ = h.m_request_json(
                "POST", "/api/nodes/gate/calibrate", {"duration_ms": True}
            )
            assert code_bool == 400

            t0 = time.monotonic()
            code_cal, cal_resp = h.m_request_json(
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

            amp = float(10.0 ** (-50.0 / 20.0)) * math.sqrt(2.0)
            engine_block = h.m_engine.m_get_config().m_get_buffer_size_samples()
            t_vec = np.arange(256, dtype=np.float32) / 48000.0
            noise_blk = (
                (amp * np.sin(2.0 * np.pi * 500.0 * t_vec)).astype(np.float32).reshape(256, 1)
            )
            blocks_per_injection = max(1, noise_blk.shape[0] // engine_block)
            start_blocks = h.m_engine.m_get_blocks_processed()
            for idx in range(160):
                before = h.m_engine.m_get_blocks_processed()
                h.m_stream_factory.m_last_stream.m_inject_samples(noise_blk)
                deadline = time.monotonic() + 2.0
                while (
                    h.m_engine.m_get_blocks_processed() < before + blocks_per_injection
                    and time.monotonic() < deadline
                ):
                    time.sleep(0.002)
                assert h.m_engine.m_get_blocks_processed() >= before + blocks_per_injection, (
                    f"DSP worker did not consume calibration injection {idx + 1} cleanly"
                )

            expected_blocks = start_blocks + 160 * blocks_per_injection
            deadline = time.monotonic() + 5.0
            while (
                h.m_engine.m_get_blocks_processed() < expected_blocks
                and time.monotonic() < deadline
            ):
                time.sleep(0.002)
            assert h.m_engine.m_get_blocks_processed() >= expected_blocks, (
                "DSP worker left injected calibration samples unprocessed"
            )

            code_g, node_resp = h.m_request_json("GET", "/api/nodes/gate")
            assert code_g == 200
            params = node_resp["data"]["params"]
            assert -46.5 <= float(params[GateParamKeys.THRESH]) <= -41.5
            assert -52.5 <= float(params[GateParamKeys.CLOSE_THRESH]) <= -45.5

            doc_gate = (
                h.m_state_store.m_get_document_snapshot()
                .m_get_nodes()[NodeIds.GATE]
                .m_get_params()
            )
            assert doc_gate[GateParamKeys.THRESH] == params[GateParamKeys.THRESH]
            assert doc_gate[GateParamKeys.CLOSE_THRESH] == params[GateParamKeys.CLOSE_THRESH]
        except Exception:
            raise
        finally:
            h.m_shutdown()
