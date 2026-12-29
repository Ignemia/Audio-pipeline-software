"""Push-to-talk release when the speech gate is unwired, through pipeline, node and broadcaster."""

import pytest

from src.api import VadHookBroadcasterService
from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphEdge
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.virtual_output import VirtualOutputNode
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K
from tests.support.vad_hook_test_helpers import VadHookTestHelpers as V

pytestmark = pytest.mark.integration

WIRED = [GraphEdge("input", "speech_gate"), GraphEdge("speech_gate", "output")]


class TestVadHookTopologyIntegration:
    """Removing the gate in the UI only rewires edges: the key must still be released."""

    @staticmethod
    def c_Rig() -> tuple[AudioGraphService, AudioPipelineService]:
        """input -> speech_gate -> output with a detector that always reports speech."""
        try:
            graph = AudioGraphService()
            gate = H.s_Make(
                ScriptedVadRunner(H.s_Flat(20_000, 0.95)),
                {
                    K.KEY_PRESET: K.PRESET_CUSTOM,
                    K.KEY_ONSET: 0.0,
                    K.KEY_HANGOVER: 0.0,
                    K.KEY_MIN_HOLD: 0.0,
                    K.KEY_SMOOTH: 0.0,
                    K.KEY_LOOKAHEAD: 40,
                },
            )
            mic, out = MicInputNode(sample_rate=K.RATE), VirtualOutputNode(sample_rate=K.RATE)
            for node in (mic, gate, out):
                assert graph.m_register_node(node).m_is_ok()
            assert graph.m_replace_edges(WIRED).m_is_ok()
            return graph, AudioPipelineService(graph, K.RATE, K.BLOCK)
        except Exception:
            raise
        finally:
            pass

    def test_unwiring_releases_and_rewiring_presses_again(self) -> None:
        """Bypassing the gate by rewiring, or breaking the path, both send active:false."""
        try:
            for edges in ([GraphEdge("input", "output")], [GraphEdge("input", "speech_gate")]):
                graph, pipe = self.c_Rig()
                tone = H.s_Tone(1.0)
                svc = VadHookBroadcasterService(pipe.m_get_voice_activity_sources)
                channel = V.s_Open(svc)
                V.s_Drain(channel)

                def run(
                    blocks: int,
                    pipe: AudioPipelineService = pipe,
                    svc: VadHookBroadcasterService = svc,
                    tone=tone,  # noqa: ANN001
                    channel=channel,  # noqa: ANN001
                ) -> list[bool]:
                    """Process blocks, poll the hook and return the broadcast flags."""
                    for i in range(blocks):
                        start = (i * K.BLOCK) % (K.RATE - K.BLOCK)
                        pipe.m_process_block(tone[start : start + K.BLOCK].copy())
                        svc.m_poll_once()
                    return [p["active"] for p in V.s_Payloads(V.s_Drain(channel))]

                assert run(400) == [True]
                assert graph.m_replace_edges(edges).m_is_ok()
                assert run(2) == [False]
                assert run(50) == []
                assert graph.m_replace_edges(WIRED).m_is_ok()
                assert run(400) == [True]
        except Exception:
            raise
        finally:
            pass
