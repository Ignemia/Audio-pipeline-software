"""M09 AEC lifecycle, basic-mode override, telemetry state, and static UI contract tests."""

import re
import time
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.dsp_core import NodeIds
from src.dsp_nodes.aec import (
    AecOperatingState,
    AecParamKeys,
    AecTelemetryKeys,
    EchoCancellationNode,
)
from src.dsp_nodes.mic_input import MicInputNode
from tests.support.m09_api_harness import M09ApiHarness


class TestM09AecLifecycleApi:
    """Lifecycle, basic macro override, telemetry idle state, and UI contracts for M09 AEC."""

    def test_ui_static_contracts_for_m09_aec_and_live_toggles(self) -> None:
        """Verify Vue/TS webapp exposes #node-aec, echo burst player, and live toggle hooks."""
        try:
            src_dir = Path(__file__).resolve().parents[2] / "frontend" / "webapp" / "src"
            combined = "\n".join(
                p.read_text(encoding="utf-8")
                for ext in ("*.ts", "*.vue")
                for p in sorted(src_dir.rglob(ext))
            )

            # The card builds its element id from the node id, so read that rule from the sources.
            card = (src_dir / "components" / "NodeCard.vue").read_text(encoding="utf-8")
            assert ':id="toDomNodeId(meta.id)"' in card, "Card id is not built from the node id"
            id_rule = re.search(
                r"function toDomNodeId\(canonicalId: string\)[^}]*?"
                r"return `(?P<prefix>[a-z-]*)\$\{canonicalId\.replace\(/_/g, '-'\)\}`;",
                combined,
            )
            assert id_rule is not None, "Missing the toDomNodeId rule"
            aec_id = NodeIds.AEC
            assert f"{aec_id}: {{ id: '{aec_id}'" in combined, "Missing the echo canceller card"
            assert id_rule.group("prefix") + aec_id.replace("_", "-") == "node-aec"

            for token in (
                "mon-btn-${meta.id}",
                "stat-aec-erle",
                "class AecEchoTestBurstPlayer",
                "syncLoopbackDevice(",
                "cancelSpeakerLoop",
                "dereverbEnabled",
                "gainSmoothMs",
                "btn-aec-echo-burst",
                "MonitorRingProcessor",
                "aecStrength",
            ):
                assert token in combined, f"Missing frontend token: {token}"
        except Exception:
            raise
        finally:
            pass

    def test_basic_mode_zero_strength_overrides_stale_adv_keys_and_bypasses_cleanly(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Basic mode aecStrength=0 overrides stale Advanced keys & stops loopback."""
        heard: list[np.ndarray] = []  # what the mic input handed on, block by block
        run_core = MicInputNode.m_process_core

        def record_core(node: MicInputNode, audio_buffer: np.ndarray) -> np.ndarray:
            """Run the mic input and keep a copy of its output."""
            try:
                output = run_core(node, audio_buffer)
                heard.append(output.copy())
                return output
            except Exception:
                raise
            finally:
                pass

        monkeypatch.setattr(MicInputNode, "m_process_core", record_core)
        h = M09ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert (
                h.m_request_json(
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
            assert h.m_loopback_service.m_is_enabled() is True

            stale_payload: dict[str, Any] = {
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
            code, resp = h.m_request_json("PUT", "/api/nodes/aec", stale_payload)
            assert code == 200 and resp["success"] is True

            aec_node = h.m_graph.m_get_node(NodeIds.AEC).m_get_data()
            assert isinstance(aec_node, EchoCancellationNode)
            assert aec_node.m_is_aec_effective() is False
            assert aec_node.m_is_loopback_required() is False
            assert float(str(aec_node.m_get_all_parameters()[AecParamKeys.RES_DEPTH_DB])) == 0.0
            assert h.m_loopback_service.m_is_enabled() is False

            t = np.arange(128, dtype=np.float32) / 48000.0
            sig = (0.3 * np.sin(2.0 * np.pi * 440.0 * t)).astype(np.float32)
            out = h.m_pipeline.m_process_block(sig, far_end_reference=sig, ref_has_signal=True)
            np.testing.assert_allclose(out.m_get_master_buffer(), heard[-1][:128], atol=1e-7)
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_engine_reconfigure_and_restart_preserves_armed_loopback(
        self, tmp_path: Path
    ) -> None:
        """Changing global buffer size or restarting engine re-arms WASAPI loopback."""
        h = M09ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert (
                h.m_request_json(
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
            assert h.m_loopback_service.m_is_enabled() is True

            assert h.m_request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            assert h.m_engine.m_is_running() is True
            assert h.m_loopback_service.m_is_enabled() is True

            assert h.m_request_json("PUT", "/api/global", {"buffer": 256})[0] == 200
            assert h.m_engine.m_is_running() is True
            assert h.m_loopback_service.m_is_enabled() is True

            assert h.m_engine.m_stop().m_is_ok()
            assert h.m_loopback_service.m_is_enabled() is False
            assert h.m_engine.m_start().m_is_ok()
            assert h.m_loopback_service.m_is_enabled() is True
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_aec_telemetry_exposes_idle_no_ref_state_and_howl_metric(
        self, tmp_path: Path
    ) -> None:
        """Telemetry reports IDLE_NO_REF and howl_bins_suppressed=0 when speaker loopback silent."""
        h = M09ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.m_request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            assert h.m_stream_factory.m_last_stream is not None

            blk = np.zeros((128, 1), dtype=np.float32)
            for _ in range(4):
                before = h.m_engine.m_get_blocks_processed()
                h.m_stream_factory.m_last_stream.m_inject_samples(blk)
                deadline = time.monotonic() + 2.0
                while (
                    h.m_engine.m_get_blocks_processed() < before + 1
                    and time.monotonic() < deadline
                ):
                    time.sleep(0.005)

            code_t, snap = h.m_request_json("GET", "/api/telemetry/snapshot")
            assert code_t == 200
            aec_cm = snap["data"]["node_metrics"]["aec"]["custom_metrics"]
            assert aec_cm[AecTelemetryKeys.AEC_STATE] == AecOperatingState.IDLE_NO_REF.value
            assert aec_cm[AecTelemetryKeys.HOWL_BINS_SUPPRESSED] == 0
        except Exception:
            raise
        finally:
            h.m_shutdown()
