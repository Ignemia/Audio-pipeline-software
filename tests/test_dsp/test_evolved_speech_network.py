"""EvolvedSpeechNetwork against hand-computed values (FP1-I-09)."""

import math
import time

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

    def test_gates_match_hand_computed_network(self) -> None:
        """Hold and reset gates equal the formula written out by hand; a pass takes under 1 ms."""
        try:
            weights, hold, reset = np.zeros((3, 3, 4))
            weights[0, 0], weights[0, 1] = 0.8, 0.5  # input, itself
            weights[1, 1], weights[1, 3] = 1.2, -0.6  # hidden (this hop), output 1 (last hop)
            weights[2, 1] = 0.9
            hold[0, 0], hold[1, 1], hold[1, 2] = 1.5, -2.0, 0.7
            reset[0, 0], reset[1, 3] = -1.1, 0.4
            network = EvolvedSpeechNetwork(
                SpeechNetworkWeights(
                    np.array([0.5]), np.array([2.0]), np.array([0, 1, 1]), weights,
                    np.array([0.1, -0.2, 0.3]), np.array([0.25, 1.0, 0.5]), 2,
                    (hold, reset, np.array([3.0, -0.5, 0.0])),
                )
            )
            assert network.m_get_weight_count() == 5 + 3 + 2 + 2 * 3 + 2

            def Open(value: float) -> float:
                """Return the logistic function."""
                return 1.0 / (1.0 + math.exp(-value))

            hidden = first = second = 0.0
            out = np.zeros(2)
            for value in (3.0, -4.0, 0.5, 9.0):
                a = (value - 0.5) / 2.0
                stay = Open(math.log(0.75 / 0.25) + 1.5 * a)
                fresh = math.tanh(0.1 + 0.8 * a + Open(3.0 - 1.1 * a) * 0.5 * hidden)
                hidden = stay * hidden + (1.0 - stay) * fresh
                stay = Open(math.log(0.01 / 0.99) - 2.0 * hidden + 0.7 * first)
                fresh = math.tanh(-0.2 + 1.2 * hidden - Open(-0.5 + 0.4 * second) * 0.6 * second)
                new_first = stay * first + (1.0 - stay) * fresh
                second += 0.5 * (math.tanh(0.3 + 0.9 * hidden) - second)
                first = new_first
                assert network.m_step_into(np.array([value]), out)
                assert np.allclose(out, (first, second), atol=1e-12)
            rng = np.random.default_rng(0)
            layers = np.repeat([0, 1, 2], (64, 64, 11))
            matrices = rng.normal(0.0, 0.3, (3, 139, 155))
            large = EvolvedSpeechNetwork(
                SpeechNetworkWeights(
                    np.zeros(16), np.ones(16), layers, matrices[0], np.zeros(139),
                    np.full(139, 0.5), 11, (matrices[1], matrices[2], np.zeros(139)),
                )
            )
            times, sound, answer = [], rng.normal(size=16), np.zeros(11)
            for _ in range(200):
                begin = time.perf_counter()
                assert large.m_step_into(sound, answer)
                times.append(time.perf_counter() - begin)
            assert sorted(times)[100] < 1e-3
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
