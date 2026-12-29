"""Milestone 11 optionality rewiring and non-blocking calibration."""

import math
import time
from pathlib import Path

import numpy as np

from src.dsp_core import NodeConfigMode, NodeIds
from src.dsp_nodes.gate import GateParamKeys
from tests.support.api_harness import ApiHarness


class TestM11GateRewireAndCalibrateApi:
    """Optionality rewiring and async P95 calibration endpoint tests."""

    def test_optionality_rewiring_and_settings_restart_hydration(self, tmp_path: Path) -> None:
        """Remove gate/aec, re-add both, and verify settings persist across restart."""
        cfg_dir = tmp_path / "cfg"
        rec_dir = tmp_path / "rec"
        h1 = ApiHarness(cfg_dir, rec_dir)
        try:
            assert h1.m_engine.m_start().m_is_ok()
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

        h2 = ApiHarness(cfg_dir, rec_dir)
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

    def test_a_gate_that_hears_nothing_is_not_calibrated(self, tmp_path: Path) -> None:
        """Refused with a reason while the audio is stopped, the gate is off or not wired."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            path = "/api/nodes/gate/calibrate"
            code, answer = h.m_request_json("POST", path, {})
            assert code == 409
            assert "audio is stopped" in answer["message"]

            assert h.m_request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            assert h.m_request_json("POST", path, {})[0] == 200
            assert h.m_request_json("PUT", "/api/nodes/gate", {"enabled": False})[0] == 200
            code, answer = h.m_request_json("POST", path, {})
            assert code == 409
            assert "gate is off" in answer["message"]

            edge = {"fromNode": "node-input", "toNode": "node-output", "toPin": "pin-in"}
            chain = {"active_nodes": ["input", "output"], "edges": [edge]}
            assert h.m_request_json("POST", "/api/graph/edges", chain)[0] == 200
            code, answer = h.m_request_json("POST", path, {})
            assert code == 409
            assert "not wired" in answer["message"]
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_gate_calibrate_endpoint_runs_non_blocking_and_updates_thresholds(
        self,
        tmp_path: Path,
    ) -> None:
        """POST /api/nodes/gate/calibrate runs async and saves the P95 levels, page or no page."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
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

            # No sound is fed yet: a call that waited for the calibration would never return.
            code_cal, cal_resp = h.m_request_json(
                "POST",
                "/api/nodes/gate/calibrate",
                {"duration_ms": 600.0},
            )
            assert code_cal == 200
            assert cal_resp["data"]["calibrating"] is True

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

            gate = h.m_graph.m_get_node(NodeIds.GATE).m_get_data()
            assert gate is not None
            measured = gate.m_get_all_parameters()[GateParamKeys.THRESH]
            saved: object = None
            deadline = time.monotonic() + 10.0
            while saved != measured and time.monotonic() < deadline:
                time.sleep(0.01)
                nodes = h.m_state_store.m_get_document_snapshot().m_get_nodes()
                saved = nodes[NodeIds.GATE].m_get_params().get(GateParamKeys.THRESH)
            assert saved == measured  # although no page has asked for the gate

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
