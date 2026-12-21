"""End-to-end HTTP integration tests for Milestone 11 Noise Gate & Default Chain Ordering."""

import time
from pathlib import Path

import numpy as np

from src.api import ApiResponseKeys
from src.config import EnvironmentJsonKeys
from src.dsp_core import NodeConfigMode
from src.dsp_nodes.gate import (
    GateConstants,
    GateDetectMode,
    GateParamKeys,
    GateState,
    GateTelemetryKeys,
)
from tests.support.m11_gate_api_harness import M11GateApiHarness


class TestM11NoiseGateApi:
    """End-to-end HTTP integration coverage for Milestone 11 Noise Gate."""

    def test_fresh_test_env_boot_chain_and_gate_defaults(self, tmp_path: Path) -> None:
        """Fresh --test-env boot chains input->aec->gate->comp->limiter->output with defaults."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code_g, graph_resp = h.m_request_json("GET", "/api/graph")
            assert code_g == 200
            assert graph_resp["data"]["ordered_ids"] == [
                "input",
                "gate",
                "aec",
                "hpf",
                "speech_gate",
                "eq",
                "limiter",
                "comp",
                "output",
            ]

            code_s, state_resp = h.m_request_json("GET", "/api/state")
            assert code_s == 200
            env = state_resp["data"][ApiResponseKeys.ENVIRONMENT]
            assert env[EnvironmentJsonKeys.IMPLEMENTED_NODES] == [
                "input",
                "gate",
                "aec",
                "hpf",
                "speech_gate",
                "denoise",
                "eq",
                "limiter",
                "comp",
                "output",
                "formant_vad",
            ]

            code_n, node_resp = h.m_request_json("GET", "/api/nodes/gate")
            assert code_n == 200
            params = node_resp["data"]["params"]
            assert params[GateParamKeys.THRESH] == GateConstants.DEFAULT_THRESH_DB
            assert params[GateParamKeys.CLOSE_THRESH] == GateConstants.DEFAULT_CLOSE_THRESH_DB
            assert params[GateParamKeys.FLOOR] == GateConstants.DEFAULT_FLOOR_DB
            assert params[GateParamKeys.DETECT_MODE] == GateDetectMode.RMS.value
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_gate_param_updates_presets_preview_and_atomic_rollback(
        self, tmp_path: Path
    ) -> None:
        """PUT /api/nodes/gate supports Basic/Advanced updates, presets, preview, and rollback."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.m_request_json("POST", "/api/settings/save", {})[0] == 200
            _, st0 = h.m_request_json("GET", "/api/state")
            save_count_before = st0["data"]["settings_status"]["save_count"]

            code, resp = h.m_request_json(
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
            assert h.m_state_store.m_get_sync_status().m_is_dirty() is False
            time.sleep(0.08)
            _, st1 = h.m_request_json("GET", "/api/state")
            assert st1["data"]["settings_status"]["save_count"] == save_count_before

            code_adv, resp_adv = h.m_request_json(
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
            adv_params = resp_adv["data"]["params"]
            assert adv_params[GateParamKeys.THRESH] == -38.0
            assert adv_params[GateParamKeys.CLOSE_THRESH] == -46.0
            assert adv_params[GateParamKeys.ATTACK] == 3.5
            assert adv_params[GateParamKeys.HOLD] == 80.0
            assert adv_params[GateParamKeys.RELEASE] == 150.0
            assert adv_params[GateParamKeys.FLOOR] == -72.0
            assert adv_params[GateParamKeys.DETECT_MODE] == GateDetectMode.PEAK.value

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
                code_err, _ = h.m_request_json("PUT", "/api/nodes/gate", bad)
                assert code_err == 400, f"Expected 400 for payload: {bad}"

            _, cur = h.m_request_json("GET", "/api/nodes/gate")
            cur_params = cur["data"]["params"]
            assert cur_params[GateParamKeys.THRESH] == -38.0
            assert cur_params[GateParamKeys.CLOSE_THRESH] == -46.0
            assert cur_params[GateParamKeys.DETECT_MODE] == GateDetectMode.PEAK.value
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_live_stream_idle_suppression_and_speech_passthrough_telemetry(
        self, tmp_path: Path
    ) -> None:
        """Live mock stream suppresses -70 dBFS idle noise (~ -40 dB) and passes speech."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            # The default chain now runs speech_gate after the noise gate; a sine tone is not
            # speech, so observe mode (bit-exact, zero latency) keeps this a noise-gate test.
            observe: dict[str, object] = {"params": {"gateMode": "observe"}}
            assert h.m_request_json("PUT", "/api/nodes/speech_gate", observe)[0] == 200
            assert h.m_request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            assert h.m_stream_factory.m_last_stream is not None

            amp_noise = float(10.0 ** (-70.0 / 20.0))
            t = np.arange(128, dtype=np.float32) / 48000.0
            noise_block = (
                (amp_noise * np.sin(2.0 * np.pi * 300.0 * t)).astype(np.float32).reshape(128, 1)
            )
            for _ in range(6):
                before = h.m_engine.m_get_blocks_processed()
                h.m_stream_factory.m_last_stream.m_inject_samples(noise_block)
                deadline = time.monotonic() + 2.0
                while (
                    h.m_engine.m_get_blocks_processed() < before + 1
                    and time.monotonic() < deadline
                ):
                    time.sleep(0.005)

            code_tel, tel = h.m_request_json("GET", "/api/telemetry/snapshot")
            assert code_tel == 200
            gate_cm = tel["data"]["node_metrics"]["gate"]["custom_metrics"]
            assert gate_cm[GateTelemetryKeys.GATE_STATE] == GateState.CLOSED.value
            assert gate_cm[GateTelemetryKeys.INPUT_ENV_DBFS] < -55.0
            assert abs(float(gate_cm[GateTelemetryKeys.GAIN_REDUCTION_DB]) - 40.0) <= 0.5

            pcm_closed = np.frombuffer(h.m_browser_stream.m_read_pcm_chunk(6 * 128), dtype="<f4")
            assert len(pcm_closed) >= 128
            assert float(np.max(np.abs(pcm_closed[-128:]))) < amp_noise * 0.015

            amp_speech = float(10.0 ** (-12.0 / 20.0))
            speech_block = (
                (amp_speech * np.sin(2.0 * np.pi * 440.0 * t)).astype(np.float32).reshape(128, 1)
            )
            for _ in range(16):
                before2 = h.m_engine.m_get_blocks_processed()
                h.m_stream_factory.m_last_stream.m_inject_samples(speech_block)
                deadline2 = time.monotonic() + 2.0
                while (
                    h.m_engine.m_get_blocks_processed() < before2 + 1
                    and time.monotonic() < deadline2
                ):
                    time.sleep(0.005)

            code_tel2, tel2 = h.m_request_json("GET", "/api/telemetry/snapshot")
            assert code_tel2 == 200
            gate_cm2 = tel2["data"]["node_metrics"]["gate"]["custom_metrics"]
            assert gate_cm2[GateTelemetryKeys.GATE_STATE] == GateState.OPEN.value
            assert gate_cm2[GateTelemetryKeys.GAIN_REDUCTION_DB] < 0.5

            pcm_open = np.frombuffer(h.m_browser_stream.m_read_pcm_chunk(16 * 128), dtype="<f4")
            assert len(pcm_open) >= 128
            assert float(np.max(np.abs(pcm_open[-128:]))) >= amp_speech * 0.7
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_gate_new_sidechain_and_auto_floor_params_via_api(self, tmp_path: Path) -> None:
        """PUT /api/nodes/gate validates sidechain bandpass, RMS window, & autoFloorMargin."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code_ok, resp_ok = h.m_request_json(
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
            p = resp_ok["data"]["params"]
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
                code_err, _ = h.m_request_json(
                    "PUT", "/api/nodes/gate", {"params": {bad_key: bad_val}}
                )
                assert code_err == 400, f"Expected 400 for {bad_key}={bad_val!r}"
        except Exception:
            raise
        finally:
            h.m_shutdown()
