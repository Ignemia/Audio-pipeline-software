"""Every preset the web page offers is taken over by its node exactly as it is written."""

from collections.abc import Callable

import pytest

from src.dsp_core import AudioNode, NodeConfigMode
from src.dsp_nodes.aec import EchoCancellationNode
from src.dsp_nodes.gate import NoiseGateNode
from src.dsp_nodes.limiter import PeakLimiterNode
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.virtual_output import VirtualOutputNode
from tests.support.webapp_presets import WebappPresets


class TestNodePresetParity:
    """These nodes have no presets of their own: the page sends the values."""

    NODES: tuple[tuple[Callable[[], AudioNode], int], ...] = (
        (NoiseGateNode, 5),
        (EchoCancellationNode, 4),
        (PeakLimiterNode, 5),
        (MicInputNode, 2),
        (VirtualOutputNode, 2),
    )

    @pytest.mark.parametrize(("create_node", "count"), NODES)
    def test_presets_are_taken_over(
        self, create_node: Callable[[], AudioNode], count: int
    ) -> None:
        """No value is refused, unknown to the node or changed by another one of the preset.

        In Advanced mode: Basic derives some of the echo canceller's values from its strength.
        """
        try:
            presets = WebappPresets.s_Get(create_node().m_get_node_id())
            assert len(presets) == count
            for name, values in presets.items():
                node = create_node()
                known = node.m_get_all_parameters()
                assert values.keys() <= known.keys(), name
                applied = node.m_apply_parameter_batch(values, mode=NodeConfigMode.ADVANCED)
                assert applied.m_is_ok(), (name, applied.m_get_message())
                assert values.items() <= node.m_get_all_parameters().items(), name
        except Exception:
            raise
        finally:
            pass
