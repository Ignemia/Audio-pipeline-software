"""HTTP tests for multi-node audition ordering, strict multi bypass, & UI monitor buttons."""

import time
from pathlib import Path

import numpy as np

from src.config import SettingsRuntimeHydrator, UserSettingsDocument
from src.dsp_graph import AuditionMode
from tests.support.implemented_env_api_harness import ImplementedEnvApiHarness


class TestPhase3AuditionAndUiApi:
    """Verifies input gain, output cap, strict multi-mode bypass, and UI monitor HTML contracts."""

    def test_live_input_gain_output_cap_and_multi_order_audition_via_http(
        self, tmp_path: Path
    ) -> None:
        """Verify solo input trim, multi-selection ordering, and outputCap ceiling via HTTP."""
        h = ImplementedEnvApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert (
                h.m_request_json(
                    "PUT", "/api/nodes/input", {"preview": True, "params": {"trim": -12.0412}}
                )[0]
                == 200
            )
            code, aud_in = h.m_request_json(
                "POST", "/api/audition", {"selected_node_ids": ["input"]}
            )
            assert code == 200 and aud_in["data"]["mode"] == "input"

            assert h.m_request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            assert h.m_stream_factory.m_last_stream is not None
            before = h.m_engine.m_get_blocks_processed()
            h.m_stream_factory.m_last_stream.m_inject_samples(
                np.full((128, 1), 0.8, dtype=np.float32)
            )
            deadline = time.monotonic() + 2.0
            while h.m_engine.m_get_blocks_processed() < before + 1 and time.monotonic() < deadline:
                time.sleep(0.005)
            snap = h.m_telemetry.m_get_snapshot_dict()
            assert float(str(snap["output_peak_dbfs"])) < -12.0

            code, aud_chain = h.m_request_json(
                "POST",
                "/api/audition",
                {"selected_node_ids": ["output", "input"]},
            )
            assert code == 200
            assert aud_chain["data"]["mode"] == "multi"
            assert aud_chain["data"]["selected_node_ids"] == ["input", "output"]

            assert (
                h.m_request_json("PUT", "/api/nodes/input", {"params": {"trim": 12.0412}})[0]
                == 200
            )
            assert (
                h.m_request_json(
                    "PUT",
                    "/api/nodes/output",
                    {"params": {"gain": 6.0, "outputCap": -12.0412}},
                )[0]
                == 200
            )
            assert (
                h.m_request_json("POST", "/api/audition", {"selected_node_ids": ["output"]})[0]
                == 200
            )
            before2 = h.m_engine.m_get_blocks_processed()
            h.m_stream_factory.m_last_stream.m_inject_samples(
                np.full((128, 1), 0.8, dtype=np.float32)
            )
            deadline = time.monotonic() + 2.0
            while (
                h.m_engine.m_get_blocks_processed() < before2 + 1 and time.monotonic() < deadline
            ):
                time.sleep(0.005)
            pcm = np.frombuffer(h.m_browser_stream.m_read_pcm_chunk(128), dtype="<f4")
            assert np.max(np.abs(pcm)) <= 0.26
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_strict_multi_mode_single_and_empty_audition_http_and_hydration(
        self, tmp_path: Path
    ) -> None:
        """Verify explicit mode='multi' honors 1-node and 0-node selections and hydrates cleanly."""
        h = ImplementedEnvApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.m_request_json("POST", "/api/monitor", {"enabled": True})[0] == 200
            assert h.m_stream_factory.m_last_stream is not None
            assert (
                h.m_request_json("PUT", "/api/nodes/input", {"params": {"trim": 12.0412}})[0]
                == 200
            )
            assert (
                h.m_request_json(
                    "PUT",
                    "/api/nodes/output",
                    {"params": {"gain": 0.0, "outputCap": -12.0412}},
                )[0]
                == 200
            )

            code, aud_out = h.m_request_json(
                "POST",
                "/api/audition",
                {"selected_node_ids": ["output"], "mode": "multi"},
            )
            assert code == 200
            assert aud_out["data"]["mode"] == "multi"
            assert aud_out["data"]["selected_node_ids"] == ["output"]

            for _ in range(4):
                before = h.m_engine.m_get_blocks_processed()
                h.m_stream_factory.m_last_stream.m_inject_samples(
                    np.full((128, 1), 0.1, dtype=np.float32)
                )
                deadline = time.monotonic() + 2.0
                while (
                    h.m_engine.m_get_blocks_processed() < before + 1
                    and time.monotonic() < deadline
                ):
                    time.sleep(0.005)
            pcm_out_only = np.frombuffer(h.m_browser_stream.m_read_pcm_chunk(512), dtype="<f4")
            assert len(pcm_out_only) >= 512
            assert np.max(np.abs(pcm_out_only[-128:])) <= 0.12

            code_empty, aud_empty = h.m_request_json(
                "POST",
                "/api/audition",
                {"selected_node_ids": [], "mode": "multi"},
            )
            assert code_empty == 200
            assert aud_empty["data"]["mode"] == "multi"
            assert aud_empty["data"]["selected_node_ids"] == []
            assert aud_empty["data"]["label"] == "Raw Bypass (No Nodes)"

            for _ in range(4):
                before2 = h.m_engine.m_get_blocks_processed()
                h.m_stream_factory.m_last_stream.m_inject_samples(
                    np.full((128, 1), 0.6, dtype=np.float32)
                )
                deadline = time.monotonic() + 2.0
                while (
                    h.m_engine.m_get_blocks_processed() < before2 + 1
                    and time.monotonic() < deadline
                ):
                    time.sleep(0.005)
            pcm_raw = np.frombuffer(h.m_browser_stream.m_read_pcm_chunk(512), dtype="<f4")
            assert len(pcm_raw) >= 512
            assert np.max(np.abs(pcm_raw[-128:])) >= 0.5

            code_bad, _ = h.m_request_json(
                "POST",
                "/api/audition",
                {"selected_node_ids": ["input"], "mode": "bogus"},
            )
            assert code_bad == 400

            doc_empty_res = UserSettingsDocument.s_FromDict(
                h.m_state_store.m_get_state_dict(), strict=True
            )
            doc_empty = doc_empty_res.m_get_data()
            assert doc_empty_res.m_is_ok() and doc_empty is not None
            assert doc_empty.m_get_audition().m_get_mode() == AuditionMode.MULTI_SUBCHAIN
            assert doc_empty.m_get_audition().m_get_selected_ids() == ()

            hydrator = SettingsRuntimeHydrator(
                discovery=h.m_discovery,
                graph=h.m_graph,
                pipeline=h.m_pipeline,
                engine=h.m_engine,
                env_policy=h.m_env_policy,
            )
            assert hydrator.m_hydrate_runtime(doc_empty, preserve_monitor=True).m_is_ok()
            assert (
                h.m_pipeline.m_get_audition_selection().m_get_mode() == AuditionMode.MULTI_SUBCHAIN
            )
            assert h.m_pipeline.m_get_audition_selection().m_get_selected_ids() == ()

            assert (
                h.m_request_json(
                    "POST",
                    "/api/audition",
                    {"selected_node_ids": ["output"], "mode": "multi"},
                )[0]
                == 200
            )
            doc_out = UserSettingsDocument.s_FromDict(
                h.m_state_store.m_get_state_dict(), strict=True
            ).m_get_data()
            assert doc_out is not None
            assert hydrator.m_hydrate_runtime(doc_out, preserve_monitor=True).m_is_ok()
            assert (
                h.m_pipeline.m_get_audition_selection().m_get_mode() == AuditionMode.MULTI_SUBCHAIN
            )
            assert h.m_pipeline.m_get_audition_selection().m_get_selected_ids() == ("output",)
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_ui_html_has_headphones_monitor_button_for_all_canvas_nodes(self) -> None:
        """Verify Vue NodeCard renders headphones audition toggle and covers all 11 nodes."""
        try:
            src_dir = Path(__file__).resolve().parents[2] / "frontend" / "webapp" / "src"
            card_vue = (src_dir / "components" / "NodeCard.vue").read_text(encoding="utf-8")
            defaults_ts = (src_dir / "constants" / "pipelineDefaults.ts").read_text(
                encoding="utf-8"
            )
            assert 'class="ra-node-monitor-btn"' in card_vue
            assert ':data-node="meta.id"' in card_vue
            assert "emit('toggle-monitor', meta.id)" in card_vue
            expected_nodes = (
                "input",
                "aec",
                "anc_input",
                "anc_filter",
                "gate",
                "denoise",
                "hpf",
                "comp",
                "eq",
                "limiter",
                "output",
            )
            for nid in expected_nodes:
                assert f"'{nid}'" in defaults_ts, f"Missing node {nid} in ALL_CANVAS_NODES"
            # A room preset sets the strength; another model would restart the app.
            presets = (src_dir / "constants" / "nodePresets.ts").read_text(encoding="utf-8")
            rooms = (src_dir / "constants" / "overarchingPresets.ts").read_text(encoding="utf-8")
            assert "model:" not in presets and "denoise.model" not in rooms
        except Exception:
            raise
        finally:
            pass
