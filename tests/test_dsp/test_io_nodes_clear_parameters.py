"""Clearing the parameters of the input and output nodes leaves the defaults on show."""

import pytest

from src.dsp_core import AudioNode
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.virtual_output import VirtualOutputNode


class TestIoNodesClearParameters:
    """The parameter map and the DSP always agree."""

    @pytest.mark.parametrize("node_class", [MicInputNode, VirtualOutputNode])
    def test_cleared_node_shows_the_values_of_a_new_one(
        self, node_class: type[MicInputNode] | type[VirtualOutputNode]
    ) -> None:
        """A changed gain is gone and no key is missing."""
        try:
            fresh: AudioNode = node_class()
            node: AudioNode = node_class()
            key = "trim" if node_class is MicInputNode else "gain"
            assert node.m_set_parameter(key, 6.0).m_is_ok()
            assert node.m_clear_parameters()
            assert node.m_get_all_parameters() == fresh.m_get_all_parameters()
        except Exception:
            raise
        finally:
            pass
