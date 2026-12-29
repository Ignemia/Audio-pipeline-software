"""AudioPipelineService reset_all_nodes behavior across shadow pool (refactor stage S4.2)."""

import numpy as np

from src.dsp_core import TelemetryKeys
from src.dsp_graph import (
    AudioGraphService,
    AudioPipelineService,
    AuditionMode,
    AuditionSelection,
    GraphEdge,
)
from tests.support.audition_switcher import AuditionSwitcher
from tests.support.reset_spy_node import ResetSpyNode


class TestResetAllNodes:
    """Pins the surviving reset_all_nodes behaviour."""

    def test_resets_every_graph_node_and_crossfader(self) -> None:
        """An audio start resets live nodes, both sides of the shadow clones and the fade."""
        try:
            graph = AudioGraphService()
            nodes: list[ResetSpyNode] = [
                ResetSpyNode("input", "In"),
                ResetSpyNode("output", "Out"),
            ]
            for node in nodes:
                graph.m_register_node(node)
            graph.m_replace_edges([GraphEdge("input", "output")])
            pipe = AudioPipelineService(
                graph_service=graph,
                sample_rate=48000,
                buffer_size=128,
            )
            AuditionSwitcher.s_Switch(pipe, AuditionSelection(AuditionMode.MIC_INPUT))
            signal = np.full(128, 0.5, dtype=np.float32)
            pipe.m_process_block(signal)
            peak_db = nodes[0].m_get_telemetry().m_to_dict()[TelemetryKeys.PEAK_DBFS]
            rms_db = nodes[1].m_get_telemetry().m_to_dict()[TelemetryKeys.RMS_DBFS]
            assert abs(peak_db - (-6.02)) < 0.1
            assert abs(rms_db - (-6.02)) < 0.1
            AuditionSwitcher.s_Switch(
                pipe, AuditionSelection(AuditionMode.SOLO_NODE, ("output",))
            )
            pipe.m_process_block(signal)

            pool = pipe.m_get_shadow_pool()
            active_shadow = pool.m_get_current().m_resolve_shadow_node(nodes[1])
            prev_shadow = pool.m_get_outgoing().m_resolve_shadow_node(nodes[0])
            assert isinstance(active_shadow, ResetSpyNode)
            assert isinstance(prev_shadow, ResetSpyNode)
            pre_active_resets = active_shadow.m_reset_calls
            pre_prev_resets = prev_shadow.m_reset_calls

            audition = vars(pipe)["_AudioPipelineService__m_audition"]
            fade = vars(audition)["_AuditionRenderer__m_crossfader"]
            assert fade.m_is_active()  # a block is shorter than the fade

            assert pipe.m_update_sample_rate(48000).m_is_ok()
            assert not fade.m_is_active()
            assert all(isinstance(n, ResetSpyNode) and n.m_reset_calls >= 1 for n in nodes)
            assert active_shadow.m_reset_calls == pre_active_resets + 1
            assert prev_shadow.m_reset_calls == pre_prev_resets + 1
            assert nodes[0].m_get_telemetry().m_to_dict()[TelemetryKeys.PEAK_DBFS] == -120.0
            assert nodes[1].m_get_telemetry().m_to_dict()[TelemetryKeys.RMS_DBFS] == -120.0
        except Exception:
            raise
        finally:
            pass
