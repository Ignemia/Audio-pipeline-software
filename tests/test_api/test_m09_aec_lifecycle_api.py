"""M09 AEC lifecycle, basic-mode override and telemetry state tests."""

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
from tests.support.api_harness import ApiHarness


class TestM09AecLifecycleApi:
    """Lifecycle, basic macro override, telemetry idle state for M09 AEC."""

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
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.m_engine.m_start().m_is_ok()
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
                    AecParamKeys.STEP_SIZE: 0.7425,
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
            np.testing.assert_allclose(out.m_master_buffer, heard[-1][:128], atol=1e-7)
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_the_level_starts_and_stops_the_speaker_capture(self, tmp_path: Path) -> None:
        """At a strength of 0 % the canceller works, and hears the speakers, in Advanced only."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.m_engine.m_start().m_is_ok()
            wires = [
                {"source_id": "input", "target_id": "aec"},
                {"source_id": "aec", "target_id": "output"},
            ]
            graph = {"edges": wires, "active_nodes": ["input", "aec", "output"]}
            assert h.m_request_json("POST", "/api/graph/edges", graph)[0] == 200
            off = {"mode": "basic", "params": {AecParamKeys.AEC_STRENGTH: 0.0}}
            assert h.m_request_json("PUT", "/api/nodes/aec", off)[0] == 200
            assert h.m_loopback_service.m_is_enabled() is False
            for level, is_captured in (("adv", True), ("basic", False)):
                assert h.m_request_json("PUT", "/api/global", {"app_mode": level})[0] == 200
                assert h.m_loopback_service.m_is_enabled() is is_captured
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_engine_reconfigure_and_restart_preserves_armed_loopback(
        self, tmp_path: Path
    ) -> None:
        """Changing global buffer size or restarting engine re-arms WASAPI loopback."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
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
            assert h.m_engine.m_is_loopback_wanted() is True
            assert h.m_loopback_service.m_is_enabled() is False  # not before the engine runs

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

    def test_solo_of_an_unwired_aec_keeps_its_reference_over_a_settings_save(
        self, tmp_path: Path
    ) -> None:
        """A full save, an import or a restart decides about speaker capture like the solo did."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            bare = {
                "edges": [{"source_id": "input", "target_id": "output"}],
                "active_nodes": ["input", "aec", "output"],
            }
            assert h.m_request_json("POST", "/api/graph/edges", bare)[0] == 200
            assert h.m_loopback_service.m_is_enabled() is False
            assert h.m_request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            solo = {"selected_node_ids": ["aec"]}
            assert h.m_request_json("POST", "/api/audition", solo)[0] == 200
            assert h.m_loopback_service.m_is_enabled() is True

            document = h.m_request_json("GET", "/api/settings")[1]["data"]["settings"]
            assert h.m_request_json("PUT", "/api/settings", document)[0] == 200
            assert h.m_loopback_service.m_is_enabled() is True

            assert h.m_request_json("POST", "/api/audition", {"selected_node_ids": ["output"]})[
                0
            ] == 200
            assert h.m_loopback_service.m_is_enabled() is False
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_aec_telemetry_exposes_idle_no_ref_state_and_howl_metric(
        self, tmp_path: Path
    ) -> None:
        """Telemetry reports IDLE_NO_REF and howl_bins_suppressed=0 when speaker loopback silent."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.m_request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            assert h.m_stream_factory.m_last_stream is not None

            blk = np.zeros((128, 1), dtype=np.float32)
            def Aec_Metrics(data: dict[str, Any]) -> dict[str, Any]:
                """The echo canceller's part of a telemetry snapshot."""
                try:
                    return data["node_metrics"]["aec"]["custom_metrics"]
                except Exception:
                    raise
                finally:
                    pass

            h.m_feed_until(
                blk,
                lambda data: (
                    Aec_Metrics(data)[AecTelemetryKeys.AEC_STATE]
                    == AecOperatingState.IDLE_NO_REF.value
                    and Aec_Metrics(data)[AecTelemetryKeys.HOWL_BINS_SUPPRESSED] == 0
                ),
            )
        except Exception:
            raise
        finally:
            h.m_shutdown()
