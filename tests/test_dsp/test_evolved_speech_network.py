"""EvolvedSpeechNetwork against hand-computed values (FP1-I-09)."""

import math

import numpy as np

from src.dsp_nodes.formant_vad import EvolvedSpeechNetwork, SpeechNetworkWeights


class TestEvolvedSpeechNetwork:
    """Order of evaluation, memory, leak, reset and refusal of bad input."""

    def __m_network(self) -> EvolvedSpeechNetwork:
        """Two inputs, one hidden node with a loop and a leak, two outputs feeding back."""
        try:
            weights = np.zeros((3, 5))
            weights[0, 0], weights[0, 2], weights[0, 4] = 0.8, 0.5, -0.3  # input 0, self, output 1
            weights[1, 1], weights[1, 2] = 0.6, 1.2  # input 1, hidden (this hop)
            weights[2, 2], weights[2, 3] = -0.7, 0.4  # hidden (this hop), output 0 (last hop)
            return EvolvedSpeechNetwork(
                SpeechNetworkWeights(
                    np.array([1.0, -1.0]),
                    np.array([2.0, 0.5]),
                    np.array([0, 1, 1]),
                    weights,
                    np.array([0.1, -0.2, 0.3]),
                    np.array([0.25, 1.0, 0.5]),
                    2,
                )
            )
        except Exception:
            raise
        finally:
            pass

    def test_matches_hand_computed_network(self) -> None:
        """Three hops equal the same formula written out by hand; reset repeats them."""
        try:
            network = self.__m_network()
            assert network.m_get_output_count() == 2
            assert network.m_get_weight_count() == 7 + 2 * 3
            features = [(3.0, -0.5), (0.0, 1.0), (-2.0, 0.0)]
            for _ in range(2):
                hidden = first = second = 0.0
                for value_a, value_b in features:
                    a, b = (value_a - 1.0) / 2.0, (value_b + 1.0) / 0.5
                    hidden += 0.25 * (
                        math.tanh(0.1 + 0.8 * a + 0.5 * hidden - 0.3 * second) - hidden
                    )
                    new_first = math.tanh(-0.2 + 0.6 * b + 1.2 * hidden)
                    second += 0.5 * (math.tanh(0.3 - 0.7 * hidden + 0.4 * first) - second)
                    first = new_first
                    out = np.zeros(2)
                    assert network.m_step_into(np.array([value_a, value_b]), out)
                    assert np.allclose(out, (first, second), atol=1e-12)
                assert np.allclose(network.m_get_state(), (hidden, first, second), atol=1e-12)
                assert network.m_reset()
        except Exception:
            raise
        finally:
            pass

    def test_bad_input_keeps_the_memory(self) -> None:
        """NaN or a wrong length is refused and changes nothing."""
        try:
            network = self.__m_network()
            out = np.zeros(2)
            assert network.m_step_into(np.array([1.0, 1.0]), out)
            before = network.m_get_state()
            assert not network.m_step_into(np.array([np.nan, 1.0]), out)
            assert not network.m_step_into(np.zeros(3), out)
            assert not network.m_step_into(np.zeros(2), np.zeros(1))
            assert np.array_equal(network.m_get_state(), before)
        except Exception:
            raise
        finally:
            pass
