"""Runs a NEAT network: leaky or gated tanh nodes, evaluated layer by layer."""

import numpy as np

from src.dsp_nodes.formant_vad.gated_speech_layer import GatedSpeechLayer
from src.dsp_nodes.formant_vad.speech_network import SpeechNetwork
from src.dsp_nodes.formant_vad.speech_network_weights import SpeechNetworkWeights


class EvolvedSpeechNetwork(SpeechNetwork):
    """state_j += leak_j * (tanh(bias_j + sum(w_ji * x_i)) - state_j), one layer after another.

    Links from earlier layers see this hop's values. Links from the same or a later layer, and
    from a node to itself, see the previous hop's values: that is the network's memory. Training
    must evaluate in exactly this order. Layers in which a node has gates are GatedSpeechLayers.
    """

    def __init__(self, weights: SpeechNetworkWeights) -> None:
        """Split the weight matrix by layer and allocate the state."""
        try:
            self.__m_weights: SpeechNetworkWeights = weights
            self.__m_inputs: int = int(weights.m_mean.shape[0])
            nodes = int(weights.m_layers.shape[0])
            self.__m_values: np.ndarray = np.zeros(self.__m_inputs + nodes, dtype=np.float64)
            self.__m_state: np.ndarray = self.__m_values[self.__m_inputs :]
            self.__m_layers: list[tuple[slice, np.ndarray, np.ndarray, np.ndarray]] = []
            self.__m_gated: dict[int, GatedSpeechLayer] = {}  # by their place in the order
            for place, layer in enumerate(np.unique(weights.m_layers)):
                members = np.flatnonzero(weights.m_layers == layer)
                rows = slice(int(members[0]), int(members[-1]) + 1)
                self.__m_layers.append(
                    (rows, weights.m_weights[rows], weights.m_bias[rows], weights.m_leak[rows])
                )
                if weights.m_hold[rows].any() or weights.m_reset[rows].any():
                    self.__m_gated[place] = GatedSpeechLayer(weights, int(layer))
        except Exception as exc:
            raise RuntimeError("Failed to initialize EvolvedSpeechNetwork") from exc
        finally:
            pass

    def m_step_into(self, features: np.ndarray, out: np.ndarray) -> bool:
        """Advance one hop; bad input leaves the memory untouched and returns False."""
        try:
            count = self.__m_weights.m_output_count
            if features.shape[0] != self.__m_inputs or out.shape[0] < count:
                return False
            if not np.isfinite(features).all():
                return False
            values = self.__m_values
            standardised = values[: self.__m_inputs]
            np.subtract(features, self.__m_weights.m_mean, out=standardised)
            np.divide(standardised, self.__m_weights.m_std, out=standardised)
            for place, (rows, weights, bias, leak) in enumerate(self.__m_layers):
                gated = self.__m_gated.get(place)
                if gated is not None:
                    gated.m_step(values, self.__m_state[rows])
                    continue
                target = np.tanh(weights @ values + bias)
                self.__m_state[rows] += leak * (target - self.__m_state[rows])
            out[:count] = self.__m_state[-count:]
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_output_count(self) -> int:
        """Return the number of outputs."""
        try:
            return self.__m_weights.m_output_count
        except Exception:
            return 0
        finally:
            pass

    def m_get_weight_count(self) -> int:
        """Return links (also those to gates), and per node its bias, time constant, reset bias."""
        try:
            net = self.__m_weights
            links = sum(np.count_nonzero(kind) for kind in (net.m_weights, net.m_hold, net.m_reset))
            opened = int(np.count_nonzero(net.m_reset.any(axis=1)))
            return int(links) + 2 * int(net.m_layers.shape[0]) + opened
        except Exception:
            return 0
        finally:
            pass

    def m_get_state(self) -> np.ndarray:
        """Return a copy of every node's current value (network view, tests)."""
        try:
            return self.__m_state.copy()
        except Exception:
            return np.zeros(0, dtype=np.float64)
        finally:
            pass

    def m_reset(self) -> bool:
        """Zero every node."""
        try:
            self.__m_values.fill(0.0)
            return True
        except Exception:
            return False
        finally:
            pass
