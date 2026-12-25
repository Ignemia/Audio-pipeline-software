"""Lets a network with lookback inputs run on the 16 bands alone."""

import numpy as np

from src.dsp_nodes.formant_vad.evolved_speech_network import EvolvedSpeechNetwork
from src.dsp_nodes.formant_vad.formant_vad_constants import FormantVadConstants as K
from src.dsp_nodes.formant_vad.lookback_inputs import LookbackInputs
from src.dsp_nodes.formant_vad.speech_network import SpeechNetwork
from src.dsp_nodes.formant_vad.speech_network_weights import SpeechNetworkWeights


class LookbackNetwork(SpeechNetwork):
    """Works out the lookback inputs of every hop itself, then asks the evolved network."""

    def __init__(self, weights: SpeechNetworkWeights) -> None:
        """Build the network and the memory of the bands."""
        try:
            self.__m_network: EvolvedSpeechNetwork = EvolvedSpeechNetwork(weights)
            self.__m_lookback: LookbackInputs = LookbackInputs(weights.m_lookback_ms)
            count = LookbackInputs.s_Count(len(weights.m_lookback_ms))
            self.__m_inputs: np.ndarray = np.zeros(count, dtype=np.float64)
        except Exception as exc:
            raise RuntimeError("Failed to initialize LookbackNetwork") from exc
        finally:
            pass

    def m_step_into(self, features: np.ndarray, out: np.ndarray) -> bool:
        """Advance one hop; bad input leaves both memories untouched and returns False."""
        try:
            if features.shape[0] != K.INPUT_COUNT or not np.isfinite(features).all():
                return False
            self.__m_inputs[: K.INPUT_COUNT] = features
            if not self.__m_lookback.m_step(self.__m_inputs):
                return False
            return self.__m_network.m_step_into(self.__m_inputs, out)
        except Exception:
            return False
        finally:
            pass

    def m_get_output_count(self) -> int:
        """Return the number of outputs."""
        try:
            return self.__m_network.m_get_output_count()
        except Exception:
            return 0
        finally:
            pass

    def m_get_weight_count(self) -> int:
        """Return the number of trained values; the lookback has none."""
        try:
            return self.__m_network.m_get_weight_count()
        except Exception:
            return 0
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear both memories."""
        try:
            return self.__m_lookback.m_reset() and self.__m_network.m_reset()
        except Exception:
            return False
        finally:
            pass
