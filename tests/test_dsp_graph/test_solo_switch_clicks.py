"""TESTS-AUDIO-07: the monitor while Solo is switched under a loud low tone, by HpfClickMeter.

The tone holds nothing above 150 Hz, so what the meter hears above 1 kHz is the switch.
"""

import numpy as np
import pytest

from src.dsp_core import NodeIds
from src.dsp_graph import AudioGraphService, AudioPipelineService, AuditionSelection, GraphEdge
from src.dsp_math import ParametricCrossfader
from src.dsp_nodes.passthrough import PassthroughAudioNode
from tests.support.bypass_probe import BypassProbe
from tests.support.bypass_test_constants import BypassTestConstants
from tests.support.hpf_click_meter import HpfClickMeter

NODES = (NodeIds.HPF, NodeIds.LIMITER, NodeIds.AEC)
MASTER: tuple[str, ...] = ()
RAW = (NodeIds.INPUT,)
PART_S = 0.35  # time between two switches: longer than every delay line and fade
LEAD = 200  # samples before a switch that are measured with it


class TestSoloSwitchClicks:
    """input -> node -> output with the real catalog node."""

    @staticmethod
    def c_Listen(
        node_id: str,
        block: int,
        phase: int,
        selections: tuple[tuple[str, ...], ...],
        with_speaker: bool = False,
    ) -> list[float]:
        """Play one part per selection; return the click at each switch in dBFS."""
        try:
            graph = AudioGraphService()
            for end in (NodeIds.INPUT, NodeIds.OUTPUT):
                assert graph.m_register_node(PassthroughAudioNode(end, end)).m_is_ok()
            assert graph.m_register_node(BypassProbe.s_Node(node_id, {})).m_is_ok()
            edges = [GraphEdge(NodeIds.INPUT, node_id), GraphEdge(node_id, NodeIds.OUTPUT)]
            assert graph.m_replace_edges(edges).m_is_ok()
            pipe = AudioPipelineService(graph_service=graph, sample_rate=BypassTestConstants.FS)

            part = BypassProbe.s_Blocks(PART_S, block)
            total = part * len(selections) * block
            tone = HpfClickMeter.s_LowBandSignal(
                BypassTestConstants.FS, total, phase, BypassTestConstants.PHASES
            )
            speaker = BypassProbe.s_EchoPair(total)[0]
            heard: list[np.ndarray] = []
            for index, start in enumerate(range(0, total, block)):
                if index % part == 0:
                    wanted = AuditionSelection.s_FromNodeIds(selections[index // part])
                    assert pipe.m_switch_audition(wanted, lambda select: select()).m_is_ok()
                output = pipe.m_process_block(
                    tone[start : start + block].copy(),
                    far_end_reference=speaker[start : start + block] if with_speaker else None,
                    ref_has_signal=with_speaker,
                )
                heard.append(output.m_get_monitor_buffer().copy())
            monitor = np.concatenate(heard)
            switches = [part * block * number for number in range(1, len(selections))]
            return [
                BypassProbe.s_ClickDbfs(monitor, at - LEAD, at + part * block - LEAD)
                for at in switches
            ]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", BypassTestConstants.BLOCKS)
    @pytest.mark.parametrize("other", [MASTER, RAW], ids=["master", "raw_input"])
    @pytest.mark.parametrize("node_id", NODES)
    def test_solo_goes_off_and_on_again_without_a_click(
        self, node_id: str, other: tuple[str, ...], block: int
    ) -> None:
        """Both ways, against the whole chain and against the bare microphone."""
        try:
            solo = (node_id,)
            for phase in range(BypassTestConstants.PHASES):
                clicks = self.c_Listen(node_id, block, phase, (other, solo, other, solo, other))
                # The very first Solo of a node with a delay is not covered: its copy is empty.
                assert max(clicks[1:]) <= BypassTestConstants.MAX_CLICK_DBFS, clicks
        except Exception:
            raise
        finally:
            pass

    def test_the_first_solo_of_a_node_without_delay_has_no_click(self) -> None:
        """The new copy of the high-pass starts from rest and is faded in."""
        try:
            for phase in range(BypassTestConstants.PHASES):
                clicks = self.c_Listen(
                    NodeIds.HPF, BypassTestConstants.BLOCK, phase, (MASTER, (NodeIds.HPF,))
                )
                assert max(clicks) <= BypassTestConstants.MAX_CLICK_DBFS, clicks
        except Exception:
            raise
        finally:
            pass

    def test_solo_of_the_echo_canceller_with_speaker_sound(self) -> None:
        """Off and on again while the canceller works."""
        try:
            solo = (NodeIds.AEC,)
            for phase in range(BypassTestConstants.PHASES):
                clicks = self.c_Listen(
                    NodeIds.AEC,
                    BypassTestConstants.BLOCK,
                    phase,
                    (MASTER, solo, MASTER, solo),
                    with_speaker=True,
                )
                assert max(clicks[1:]) <= BypassTestConstants.MAX_CLICK_DBFS, clicks
        except Exception:
            raise
        finally:
            pass

    def test_the_meter_hears_a_switch_without_a_fade(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Control: the step back to the bare microphone is loud when nothing blends it."""
        try:
            monkeypatch.setattr(ParametricCrossfader, "m_start", lambda _fader: True)
            clicks = self.c_Listen(
                NodeIds.HPF, BypassTestConstants.BLOCK, 1, (RAW, (NodeIds.HPF,), RAW)
            )
            assert clicks[-1] > BypassTestConstants.MAX_CLICK_DBFS + 30.0, clicks
        except Exception:
            raise
        finally:
            pass
