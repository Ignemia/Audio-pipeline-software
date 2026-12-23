"""One layer of an evolved network in which nodes have gates, like those of a GRU."""

import numpy as np

from src.dsp_nodes.formant_vad.formant_vad_constants import FormantVadConstants as K
from src.dsp_nodes.formant_vad.speech_network_weights import SpeechNetworkWeights


class GatedSpeechLayer:
    """The hold gate says how much of the old value stays, the reset gate how much past is heard.

    hold  = sigmoid(-logit(leak) + sum(hold weights * x)); without hold weights 1 - leak
    reset = sigmoid(reset bias + sum(reset weights * x)); without reset weights 1
    new   = tanh(bias + sum(w * present x) + reset * sum(w * x of the hop before))
    state = hold * state + (1 - hold) * new
    """

    def __init__(self, network: SpeechNetworkWeights, layer: int) -> None:
        """Split the layer's links into present and past ones and allocate every buffer."""
        try:
            members = np.flatnonzero(network.m_layers == layer)
            self.m_rows: slice = slice(int(members[0]), int(members[-1]) + 1)
            rows, inputs = self.m_rows, network.m_mean.shape[0]
            present = np.concatenate([np.ones(inputs, dtype=bool), network.m_layers < layer])
            weights = network.m_weights[rows]
            hold, reset = network.m_hold[rows], network.m_reset[rows]
            self.__m_links: np.ndarray = np.concatenate(
                [weights * present, weights * ~present, hold, reset]
            )
            count = members.shape[0]
            self.__m_sums: np.ndarray = np.zeros(4 * count)
            self.__m_new, self.__m_past, self.__m_take, self.__m_open = np.split(self.__m_sums, 4)
            self.__m_bias: np.ndarray = network.m_bias[rows]
            self.__m_leak: np.ndarray = network.m_leak[rows]
            leak = np.minimum(self.__m_leak, K.GATED_LEAK_MAX)
            self.__m_hold_bias: np.ndarray = np.log((1.0 - leak) / leak)
            self.__m_reset_bias: np.ndarray = network.m_reset_bias[rows]
            self.__m_no_hold: np.ndarray = ~hold.any(axis=1)
            self.__m_no_reset: np.ndarray = ~reset.any(axis=1)
        except Exception as exc:
            raise RuntimeError("Failed to initialize GatedSpeechLayer") from exc
        finally:
            pass

    def m_step(self, values: np.ndarray, state: np.ndarray) -> bool:
        """Advance the layer's part of the state one hop; nothing is allocated."""
        try:
            new, past, take, opened = self.__m_new, self.__m_past, self.__m_take, self.__m_open
            np.matmul(self.__m_links, values, out=self.__m_sums)
            take += self.__m_hold_bias
            opened += self.__m_reset_bias
            np.negative(opened, out=opened)
            gates = self.__m_sums[2 * new.shape[0] :]
            np.clip(gates, -K.GATE_LIMIT, K.GATE_LIMIT, out=gates)
            np.exp(gates, out=gates)
            gates += 1.0
            np.reciprocal(gates, out=gates)
            np.copyto(take, self.__m_leak, where=self.__m_no_hold)
            np.copyto(opened, 1.0, where=self.__m_no_reset)
            past *= opened
            new += past
            new += self.__m_bias
            np.tanh(new, out=new)
            new -= state
            new *= take
            state += new
            return True
        except Exception:
            raise
        finally:
            pass
