"""HTTP tests for multi-node audition ordering, & strict multi bypass."""

from pathlib import Path

import numpy as np

from src.config import SettingsDocumentReader, SettingsRuntimeHydrator
from src.dsp_graph import AuditionMode
from tests.support.api_harness import ApiHarness
from tests.support.browser_pcm_reader import BrowserPcmReader


class TestPhase3AuditionAndUiApi:
    """Verifies input gain, output cap, and strict multi-mode bypass."""

    def test_live_input_gain_output_cap_and_multi_order_audition_via_http(
        self, tmp_path: Path
    ) -> None:
        """Verify solo input trim, multi-selection ordering, and outputCap ceiling via HTTP."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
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
            h.m_feed(np.full((128, 1), 0.8, dtype=np.float32))
            snap = h.m_telemetry.m_get_snapshot_dict()
            assert -15.0 < float(str(snap["output_peak_dbfs"])) < -12.0  # 0.8 less 12 dB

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
            # The first block, played before the cap was set, still waits in front of this one.
            h.m_feed(np.full((128, 1), 0.8, dtype=np.float32))
            pcm = BrowserPcmReader.s_ReadQueued(h.m_browser_stream)
            assert pcm.size == 2 * 128
            assert 0.24 <= np.max(np.abs(pcm[128:])) <= 0.26
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_a_preview_is_heard_but_not_saved(self, tmp_path: Path) -> None:
        """The node of an open dialog plays, while the user's own choice stays in the settings."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            own = {"selected_node_ids": ["output"]}
            assert h.m_request_json("POST", "/api/audition", own)[0] == 200
            before = h.m_request_json("GET", "/api/state")[1]["data"]
            preview = {"selected_node_ids": ["gate"], "preview": True}
            code, answer = h.m_request_json("POST", "/api/audition", preview)
            assert code == 200 and answer["data"]["mode"] == "solo"
            state = h.m_request_json("GET", "/api/state")[1]["data"]
            assert state["audition"]["selected_node_ids"] == ["gate"]
            assert state["settings"]["graph"]["audition"]["selected_node_ids"] == ["output"]
            assert state["settings_status"]["revision"] == before["settings_status"]["revision"]
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_strict_multi_mode_single_and_empty_audition_http_and_hydration(
        self, tmp_path: Path
    ) -> None:
        """Verify explicit mode='multi' honors 1-node and 0-node selections and hydrates cleanly."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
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
                h.m_feed(np.full((128, 1), 0.1, dtype=np.float32))
            pcm_out_only = BrowserPcmReader.s_ReadQueued(h.m_browser_stream)
            assert 0.08 <= np.max(np.abs(pcm_out_only[-128:])) <= 0.12

            code_empty, aud_empty = h.m_request_json(
                "POST",
                "/api/audition",
                {"selected_node_ids": [], "mode": "multi"},
            )
            assert code_empty == 200
            assert aud_empty["data"]["mode"] == "multi"
            assert aud_empty["data"]["selected_node_ids"] == []
            assert aud_empty["data"]["label"] == "Microphone without filters"

            for _ in range(4):
                h.m_feed(np.full((128, 1), 0.6, dtype=np.float32))
            pcm_raw = BrowserPcmReader.s_ReadQueued(h.m_browser_stream)
            assert 0.5 <= np.max(np.abs(pcm_raw[-128:])) <= 0.61  # neither gain nor cap

            code_bad, _ = h.m_request_json(
                "POST",
                "/api/audition",
                {"selected_node_ids": ["input"], "mode": "bogus"},
            )
            assert code_bad == 400

            doc_empty_res = SettingsDocumentReader.s_ReadComplete(
                h.m_state_store.m_get_state_dict()
            )
            doc_empty = doc_empty_res.m_get_data()
            assert doc_empty_res.m_is_ok() and doc_empty is not None
            assert doc_empty.m_get_audition().m_mode == AuditionMode.MULTI_SUBCHAIN
            assert doc_empty.m_get_audition().m_selected_ids == ()

            hydrator = SettingsRuntimeHydrator(
                discovery=h.m_discovery,
                graph=h.m_graph,
                pipeline=h.m_pipeline,
                engine=h.m_engine,
                env_policy=h.m_env_policy,
            )
            assert hydrator.m_hydrate_runtime(doc_empty, preserve_monitor=True).m_is_ok()
            assert (
                h.m_pipeline.m_get_audition_selection().m_mode == AuditionMode.MULTI_SUBCHAIN
            )
            assert h.m_pipeline.m_get_audition_selection().m_selected_ids == ()

            assert (
                h.m_request_json(
                    "POST",
                    "/api/audition",
                    {"selected_node_ids": ["output"], "mode": "multi"},
                )[0]
                == 200
            )
            doc_out = SettingsDocumentReader.s_ReadComplete(
                h.m_state_store.m_get_state_dict()
            ).m_get_data()
            assert doc_out is not None
            assert hydrator.m_hydrate_runtime(doc_out, preserve_monitor=True).m_is_ok()
            assert (
                h.m_pipeline.m_get_audition_selection().m_mode == AuditionMode.MULTI_SUBCHAIN
            )
            assert h.m_pipeline.m_get_audition_selection().m_selected_ids == ("output",)
        except Exception:
            raise
        finally:
            h.m_shutdown()
