"""End-to-end HTTP integration tests for M09 I/O Conditioning, WASAPI Loopback, and AEC."""

from pathlib import Path
from typing import Any

import pytest

from src.api import ApiResponseKeys
from src.audio import LoopbackJsonKeys
from src.config import (
    EnvironmentJsonKeys,
    SettingsJsonKeys,
)
from src.dsp_core import NodeConfigMode, NodeIds, ServiceResult
from src.dsp_graph import AuditionMode, GraphConstants
from src.dsp_nodes.aec import AecDelayMode, AecParamKeys
from src.dsp_nodes.io_common import IoNodeParamKeys
from tests.support.api_harness import ApiHarness
from tests.support.comp_limiter_api_constants import CompLimiterApiConstants


class TestM09IoAndAecApi:
    """Integration coverage for M09 loopback REST API, optional AEC wiring, & I/O."""

    def test_devices_and_loopback_endpoint_and_state(self, tmp_path: Path) -> None:
        """GET /api/devices exposes playback_outputs; POST /api/audio/loopback switches targets."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, devs = h.m_request_json("GET", "/api/devices")
            assert code == 200
            outputs = devs["data"][ApiResponseKeys.PLAYBACK_OUTPUTS]
            assert isinstance(outputs, list) and len(outputs) == 2
            assert outputs[0][LoopbackJsonKeys.ID] == "{mock-render-spk}"

            code_st, st0 = h.m_request_json("GET", "/api/state")
            assert code_st == 200
            lb0 = st0["data"][ApiResponseKeys.LOOPBACK]
            assert lb0[LoopbackJsonKeys.ENABLED] is False
            assert h.m_engine.m_start().m_is_ok()

            code_lb, lb_resp = h.m_request_json(
                "POST",
                "/api/audio/loopback",
                {ApiResponseKeys.DEVICE_ID: "{mock-render-usb}", SettingsJsonKeys.ENABLED: True},
            )
            assert code_lb == 200
            assert lb_resp["data"][LoopbackJsonKeys.ENABLED] is True
            assert lb_resp["data"][LoopbackJsonKeys.ID] == "{mock-render-usb}"

            code_bad, _ = h.m_request_json(
                "POST",
                "/api/audio/loopback",
                {ApiResponseKeys.DEVICE_ID: 123, SettingsJsonKeys.ENABLED: True},
            )
            assert code_bad == 400

            code_off, off_resp = h.m_request_json(
                "POST",
                "/api/audio/loopback",
                {ApiResponseKeys.DEVICE_ID: "default", SettingsJsonKeys.ENABLED: False},
            )
            assert code_off == 200
            assert off_resp["data"][LoopbackJsonKeys.ENABLED] is False
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_a_failed_speaker_scan_is_not_an_empty_list(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """ARCH-AUDIO-03: the answer names the reason and leaves the page its last list."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            monkeypatch.setattr(
                h.m_loopback_service, "m_list_devices", lambda: ServiceResult.s_Err("refused")
            )
            code, devs = h.m_request_json("GET", "/api/devices")
            assert code == 200
            assert devs["data"][ApiResponseKeys.PLAYBACK_PROBLEM] == "refused"
            assert ApiResponseKeys.PLAYBACK_OUTPUTS not in devs["data"]
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_test_env_unlocks_optional_aec_hidden_by_default_and_supports_rewire_and_solo(
        self,
        tmp_path: Path,
    ) -> None:
        """Fresh --test-env boot chains AEC, supports re-splicing, solo, and preview."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            _, st0 = h.m_request_json("GET", "/api/state")
            active0 = st0["data"]["settings"]["graph"]["active_nodes"]
            env = st0["data"][ApiResponseKeys.ENVIRONMENT]
            assert active0 == list(CompLimiterApiConstants.V4_CHAIN)
            assert env[EnvironmentJsonKeys.IMPLEMENTED_NODES] == list(
                CompLimiterApiConstants.IMPLEMENTED_NODES
            )
            assert h.m_engine.m_is_loopback_wanted() is True
            assert h.m_engine.m_start().m_is_ok()

            code_rem, rem_resp = h.m_request_json(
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
            assert h.m_loopback_service.m_is_enabled() is False

            code_wire, wire_resp = h.m_request_json(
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
            assert h.m_loopback_service.m_is_enabled() is True

            code_aud, aud_resp = h.m_request_json(
                "POST",
                "/api/audition",
                {"selected_node_ids": [NodeIds.AEC]},
            )
            assert code_aud == 200
            assert aud_resp["data"]["mode"] == AuditionMode.SOLO_NODE.value
            assert aud_resp["data"]["selected_node_ids"] == [NodeIds.AEC]
            assert aud_resp["data"]["label"] == "Solo (input -> aec)"

            code_ok, upd_aec = h.m_request_json(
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
            assert h.m_state_store.m_get_sync_status().m_is_dirty() is False

            code_err, _ = h.m_request_json(
                "PUT",
                "/api/nodes/aec",
                {"params": {AecParamKeys.TAIL_MS: 9999.0}},
            )
            assert code_err == 400
            _, cur_aec = h.m_request_json("GET", "/api/nodes/aec")
            assert cur_aec["data"]["params"][AecParamKeys.AEC_STRENGTH] == 82.0

            assert (
                h.m_request_json(
                    "PUT",
                    "/api/nodes/output",
                    {"preview": True, "params": {IoNodeParamKeys.OUTPUT_CAP: -12.0}},
                )[0]
                == 200
            )
            assert (
                h.m_request_json(
                    "PUT",
                    "/api/nodes/output",
                    {"params": {IoNodeParamKeys.OUTPUT_CAP: 3.0}},
                )[0]
                == 400
            )
            _, cur_out = h.m_request_json("GET", "/api/nodes/output")
            assert cur_out["data"]["params"][IoNodeParamKeys.OUTPUT_CAP] == -12.0
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_settings_roundtrip_hydrates_aec_and_io_params(self, tmp_path: Path) -> None:
        """AEC, input and output settings of one run are back on the nodes after a restart."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert (
                h.m_request_json(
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
                h.m_request_json(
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
                h.m_request_json(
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
                h.m_request_json(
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
        except Exception:
            raise
        finally:
            h.m_shutdown()

        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            in_node: Any = h.m_graph.m_get_node(GraphConstants.INPUT_NODE_ID).m_get_data()
            out_node = h.m_graph.m_get_node(GraphConstants.OUTPUT_NODE_ID).m_get_data()
            aec_node = h.m_graph.m_get_node(NodeIds.AEC).m_get_data()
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
            assert aec_params[AecParamKeys.AEC_STRENGTH] == 90.0
            assert aec_params[AecParamKeys.ROOM_RT60_MS] == 700.0
            assert aec_params[AecParamKeys.DEREVERB_ENABLED] is True
            assert h.m_engine.m_start().m_is_ok()  # opens the armed speaker capture
            assert (
                h.m_loopback_service.m_get_status_dict()[LoopbackJsonKeys.ID]
                == "{mock-render-usb}"
            )
            assert h.m_loopback_service.m_is_enabled() is True
        except Exception:
            raise
        finally:
            h.m_shutdown()
