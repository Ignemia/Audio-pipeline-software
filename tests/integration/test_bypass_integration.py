"""Task 10-002 (KD-021): click-free bypass inside the real pipeline and over HTTP."""

import time
from http import HTTPStatus
from pathlib import Path

import numpy as np
import pytest

from src.app import DefaultPipelineCatalog
from src.audio import AudioEngineConstants
from src.config import RuntimeEnvironmentMode, RuntimeEnvironmentPolicy
from src.dsp_core import NodeConfigMode, NodeIds
from src.dsp_graph import AudioPipelineService
from tests.support.bypass_probe import BypassProbe
from tests.support.bypass_test_constants import BypassTestConstants as B
from tests.support.hpf_click_meter import HpfClickMeter
from tests.support.live_audio_feeder import LiveAudioFeeder
from tests.support.live_update_test_constants import LiveUpdateTestConstants as L
from tests.support.m11_gate_api_harness import M11GateApiHarness

pytestmark = pytest.mark.integration


class TestBypassIntegration:
    """T-BYP-20..21."""

    def test_t_byp_20_http_bypass_toggles_cost_no_blocks(self, tmp_path: Path) -> None:
        """T-BYP-20: PUT enabled on every switched node while audio flows raises no DSP error."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        feeder = LiveAudioFeeder(h, L.REAL_TIME_BLOCK_S)
        try:
            assert h.m_engine.m_start().m_is_ok()
            feeder.m_start()
            replies: set[tuple[int, bool]] = set()
            deadline = time.monotonic() + B.LIVE_STRESS_S
            while time.monotonic() < deadline:
                for enabled in (False, True):
                    for node_id in B.NODE_IDS:
                        code, body = h.m_request_json(
                            "PUT", f"/api/nodes/{node_id}", {"enabled": enabled, "preview": True}
                        )
                        replies.add((code, body["data"]["enabled"] == enabled))
            assert replies == {(HTTPStatus.OK, True)}
            assert feeder.m_stop(), "the feeder thread failed"
            assert feeder.m_wait_until_processed() == feeder.m_get_blocks_sent() > 0
            ring = h.m_engine.m_get_ring_metrics()[AudioEngineConstants.KEY_INPUT_RING]
            assert ring.m_get_overrun_count() == 0
            assert h.m_engine.m_get_dsp_error_count() == 0, h.m_engine.m_get_last_dsp_error()
            for node in h.m_graph.m_get_all_nodes():
                assert node.m_get_fault_state().m_get_total_failures() == 0
        except Exception:
            raise
        finally:
            feeder.m_stop()
            h.m_shutdown()

    @pytest.mark.parametrize("node_id", B.NODE_IDS)
    def test_t_byp_21_pipeline_output_is_click_free(self, node_id: str) -> None:
        """T-BYP-21: switching one node in the default chain keeps the master output clean."""
        try:
            graph = DefaultPipelineCatalog.s_BuildGraph(
                RuntimeEnvironmentPolicy(mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY)
            )
            nodes = {node.m_get_node_id(): node for node in graph.m_get_all_nodes()}
            for other, node in nodes.items():
                node.m_set_enabled(other in (NodeIds.INPUT, NodeIds.OUTPUT, node_id))
            # A flat equalizer or a gate without lookahead stays clean even with a hard switch.
            assert nodes[node_id].m_set_config_mode(NodeConfigMode.ADVANCED)
            audible = B.AUDIBLE_PARAMS.get(node_id, {})
            assert nodes[node_id].m_apply_parameter_batch(audible).m_is_ok()
            pipe = AudioPipelineService(graph_service=graph, sample_rate=B.FS, buffer_size=B.BLOCK)
            off = BypassProbe.s_Blocks(B.WARM_S, B.BLOCK)
            on = off + BypassProbe.s_Blocks(B.BYPASS_S, B.BLOCK)
            total = (on + BypassProbe.s_Blocks(B.RESUME_S, B.BLOCK)) * B.BLOCK

            def process(block: np.ndarray) -> np.ndarray:
                """Return the master buffer of one block."""
                return pipe.m_process_block(block.copy()).m_get_master_buffer()

            def on_block(i: int) -> bool:
                """Switch the node off and on again."""
                return nodes[node_id].m_set_enabled(i != off) if i in (off, on) else True

            x = HpfClickMeter.s_LowBandSignal(B.FS, total, 1, B.PHASES)
            y = HpfClickMeter.s_RunBlocks(process, x * B.PIPELINE_LEVEL, B.BLOCK, on_block)
            click = BypassProbe.s_ClickDbfs(y, off * B.BLOCK, total)
            assert click <= B.MAX_CLICK_DBFS, click
        except Exception:
            raise
        finally:
            pass
