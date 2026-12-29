"""End-to-end tests for --test-env isolation, preview vs rollback, and A/B manifest tagging."""

import time
from pathlib import Path

import numpy as np

from src.api import ApiResponseKeys
from src.config import EnvironmentJsonKeys
from tests.support.api_harness import ApiHarness


class TestPhase3EnvAndRecordingApi:
    """Verifies implemented-only HTTP enforcement, live preview/rollback, and manifest tags."""

    def test_implemented_only_locks_unimplemented_nodes_across_rest_api(
        self, tmp_path: Path
    ) -> None:
        """Verify stubbed nodes are rejected cleanly across PUT nodes, graph, and settings."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, state = h.m_request_json("GET", "/api/state")
            assert code == 200
            env = state["data"][ApiResponseKeys.ENVIRONMENT]
            assert env[EnvironmentJsonKeys.IMPLEMENTED_ONLY] is True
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
            ]
            assert "anc_filter" in env[EnvironmentJsonKeys.LOCKED_NODES]
            assert "comp" not in env[EnvironmentJsonKeys.LOCKED_NODES]
            assert "limiter" not in env[EnvironmentJsonKeys.LOCKED_NODES]

            code, graph_resp = h.m_request_json("GET", "/api/graph")
            assert code == 200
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

            code, _ = h.m_request_json(
                "PUT", "/api/nodes/anc_filter", {"params": {"cutoff": 100.0}}
            )
            assert code == 400

            code, _ = h.m_request_json(
                "POST",
                "/api/graph/edges",
                {
                    "edges": [
                        {"fromNode": "node-input", "toNode": "node-anc_filter", "toPin": "pin-in"},
                        {"fromNode": "node-anc_filter", "toNode": "node-output", "toPin": "pin-in"},
                    ]
                },
            )
            assert code == 400

            code, _ = h.m_request_json(
                "POST", "/api/audition", {"selected_node_ids": ["anc_filter"]}
            )
            assert code == 400

            code, _ = h.m_request_json("PUT", "/api/nodes/comp", {"params": {"ratio": 3.0}})
            assert code == 200

            code, cur_settings = h.m_request_json("GET", "/api/settings")
            assert code == 200
            bad_doc = dict(cur_settings["data"]["settings"])
            bad_doc["graph"]["active_nodes"] = ["input", "anc_filter", "output"]
            code, _ = h.m_request_json("PUT", "/api/settings", {"settings": bad_doc})
            assert code == 400
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_live_preview_skips_disk_persist_and_invalid_param_rolls_back(
        self, tmp_path: Path
    ) -> None:
        """Verify preview=True applies transiently and invalid batch preserves last valid state."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, _ = h.m_request_json("POST", "/api/settings/save", {})
            assert code == 200
            _, st0 = h.m_request_json("GET", "/api/state")
            save_count_before = st0["data"]["settings_status"]["save_count"]

            code, upd = h.m_request_json(
                "PUT",
                "/api/nodes/input",
                {"preview": True, "params": {"trim": 6.0}},
            )
            assert code == 200
            assert upd["data"]["params"]["trim"] == 6.0
            assert h.m_state_store.m_get_sync_status().m_is_dirty() is False
            _, st1 = h.m_request_json("GET", "/api/state")
            assert st1["data"]["settings_status"]["save_count"] == save_count_before

            code, err_resp = h.m_request_json(
                "PUT",
                "/api/nodes/input",
                {"bypassed": True, "params": {"trim": "not-valid"}},
            )
            assert code == 400
            assert err_resp["success"] is False

            _, cur_node = h.m_request_json("GET", "/api/nodes/input")
            assert cur_node["data"]["enabled"] is True
            assert cur_node["data"]["params"]["trim"] == 6.0

            code, _ = h.m_request_json(
                "PUT",
                "/api/nodes/input",
                {"preview": False, "params": {"trim": -3.0}},
            )
            assert code == 200
            deadline = time.monotonic() + 5.0  # the save waits for a quiet moment first
            _, st2 = h.m_request_json("GET", "/api/state")
            while (
                st2["data"]["settings_status"]["save_count"] == save_count_before
                and time.monotonic() < deadline
            ):
                time.sleep(0.02)
                _, st2 = h.m_request_json("GET", "/api/state")
            assert st2["data"]["settings_status"]["save_count"] > save_count_before
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_ab_recording_in_test_env_tags_manifest_and_preserves_wavs(
        self, tmp_path: Path
    ) -> None:
        """Verify A/B recording captures environment_mode and input device tags in manifest."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.m_request_json("PUT", "/api/global", {"input_device_index": 2})[0] == 200
            # only the output gain may change the level, so that it shows what the take holds
            voice_path = ("gate", "aec", "hpf", "speech_gate", "denoise", "eq", "comp", "limiter")
            for node_id in voice_path:
                off: dict[str, object] = {"bypassed": True}
                assert h.m_request_json("PUT", f"/api/nodes/{node_id}", off)[0] == 200
            assert (
                h.m_request_json("PUT", "/api/nodes/output", {"params": {"gain": -6.0}})[0] == 200
            )
            assert (
                h.m_request_json("POST", "/api/audition", {"selected_node_ids": ["output"]})[0]
                == 200
            )
            assert h.m_request_json("POST", "/api/recordings/start", {})[0] == 200

            # Longer than the chain holds the voice back: before that a take has no sound.
            t = np.arange(12 * 1024, dtype=np.float32) / 48000.0
            sound = (0.4 * np.sin(2.0 * np.pi * 440.0 * t)).astype(np.float32).reshape(-1, 1)
            for part in np.split(sound, 12):
                assert h.m_feed(part)

            code, stop_resp = h.m_request_json("POST", "/api/recordings/stop", {})
            assert code == 200
            manifest = stop_resp["data"]
            assert manifest["environment_mode"] == "implemented_only"
            audio_base = f"/api/recordings/{manifest['recording_id']}/audio/"
            assert manifest["raw_audio_url"] == f"{audio_base}raw"
            assert manifest["processed_audio_url"] == f"{audio_base}processed"
            assert manifest["frame_count"] > 0
            assert abs(manifest["rms_delta_db"] - (-6.0)) < 0.15
            assert manifest["input_device_name"] == "Legacy Headset Mic"
            assert manifest["input_device_index"] == 2
            assert (
                manifest["node_params_snapshot"]["input"]["params"]["dev"] == "Legacy Headset Mic"
            )
        except Exception:
            raise
        finally:
            h.m_shutdown()
