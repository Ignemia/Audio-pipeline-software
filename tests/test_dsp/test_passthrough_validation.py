"""The passthrough placeholder refuses bad values before anything is saved or set."""

from src.dsp_core import NodeIds
from src.dsp_nodes.passthrough import PassthroughAudioNode


class TestPassthroughValidation:
    """The check and the set give the same answer."""

    def test_bad_values_are_refused_by_the_check(self) -> None:
        """Gain, cap and polarity are checked without being set."""
        try:
            node = PassthroughAudioNode(NodeIds.ANC_INPUT, "ANC Mic Input")
            before = node.m_get_all_parameters()
            for key, value in (("trim", 99.0), ("outputCap", 5.0), ("phaseInvert", "yes")):
                assert node.m_validate_parameter(key, value).m_is_err(), key
            assert node.m_validate_parameter("trim", 3.0).m_is_ok()
            assert node.m_get_all_parameters() == before
        except Exception:
            raise
        finally:
            pass

    def test_a_batch_with_one_bad_value_sets_nothing(self) -> None:
        """Earlier keys of a refused batch are not applied."""
        try:
            node = PassthroughAudioNode(NodeIds.ANC_FILTER, "ANC Filter")
            before = node.m_get_all_parameters()
            refused = node.m_apply_parameter_batch({"trim": 3.0, "outputCap": 5.0})
            assert refused.m_is_err()
            assert node.m_get_all_parameters() == before
        except Exception:
            raise
        finally:
            pass
