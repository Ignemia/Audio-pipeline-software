"""Input audio to decisions: 16 kHz resampling, 20 ms hops, 16 bands, network."""

import numpy as np

from src.dsp_core import ServiceResult
from src.dsp_math import (
    FormantBandAnalyzer,
    FormantBandConstants,
    MonoHopFramer,
    StreamingResampler,
)
from src.dsp_nodes.formant_vad.evolved_speech_network import EvolvedSpeechNetwork
from src.dsp_nodes.formant_vad.formant_decision import FormantDecision
from src.dsp_nodes.formant_vad.formant_detector.utils import (
    Formant_Default_Model_Path,
    Formant_Read_Model,
)
from src.dsp_nodes.formant_vad.formant_vad_constants import FormantVadConstants as K
from src.dsp_nodes.formant_vad.lookback_network import LookbackNetwork
from src.dsp_nodes.formant_vad.speech_network import SpeechNetwork


class FormantDetector:
    """Feeds the main network and keeps the decision of every hop finished in the last block."""

    def __init__(self) -> None:
        """Pre-allocate everything one block can need."""
        try:
            hop, frame = FormantBandConstants.HOP_SAMPLES, FormantBandConstants.FRAME_SAMPLES
            self.__m_resampler: StreamingResampler = StreamingResampler()
            self.__m_framer: MonoHopFramer = MonoHopFramer(hop)
            self.__m_analyzer: FormantBandAnalyzer = FormantBandAnalyzer()
            self.__m_network: SpeechNetwork | None = None
            self.__m_hop: np.ndarray = np.zeros(hop, dtype=np.float32)
            self.__m_frame: np.ndarray = np.zeros(frame, dtype=np.float32)
            self.__m_features: np.ndarray = np.zeros((K.MAX_HOPS_PER_BLOCK, K.INPUT_COUNT))
            self.__m_raw: np.ndarray = np.zeros(K.OUTPUT_COUNT, dtype=np.float64)
            self.__m_decisions: list[FormantDecision] = [
                FormantDecision() for _ in range(K.MAX_HOPS_PER_BLOCK)
            ]
            self.__m_hop_count: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize FormantDetector") from exc
        finally:
            pass

    @staticmethod
    def s_DefaultModelPath() -> str:
        """Return the path of the shipped model."""
        try:
            return Formant_Default_Model_Path()
        except Exception:
            return K.MODEL_FILE_NAME
        finally:
            pass

    def m_load(self, model_path: str = "") -> ServiceResult[bool]:
        """Load the model file ('' = shipped one); on error the current network stays."""
        try:
            path = model_path.strip() or FormantDetector.s_DefaultModelPath()
            result = Formant_Read_Model(path)
            networks = result.m_get_data()
            if result.m_is_err() or networks is None:
                return ServiceResult.s_Err(result.m_get_message(), result.m_get_code(), False)
            weights = networks[K.MAIN_NETWORK]
            kind = LookbackNetwork if weights.m_lookback_ms else EvolvedSpeechNetwork
            self.__m_network = kind(weights)
            self.m_reset()
            return ServiceResult.s_Ok(True, K.MSG_MODEL_OK)
        except Exception as exc:
            return ServiceResult.s_Err(f"{K.MSG_MODEL_INVALID}: {exc}", data=False)
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Set the host sample rate and start over."""
        try:
            rate = FormantBandConstants.SAMPLE_RATE
            return self.__m_resampler.m_configure(sample_rate, rate).m_is_ok() and self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_is_ready(self) -> bool:
        """Return True once a model is loaded."""
        try:
            return self.__m_network is not None
        except Exception:
            return False
        finally:
            pass

    def m_run(self, audio: np.ndarray, count: int) -> int:
        """Process audio[:count]; returns how many hops finished (their decisions are kept)."""
        try:
            self.__m_hop_count = 0
            if self.__m_network is None:
                return 0
            resampled = self.__m_resampler.m_process(audio[:count])
            total = int(resampled.shape[0])
            position = 0
            while position < total:
                position += self.__m_framer.m_push(resampled[position:], total - position)
                while self.__m_framer.m_has_hop():
                    self.__m_framer.m_pop_hop(self.__m_hop)
                    self.__m_run_hop(self.__m_network)
            return self.__m_hop_count
        except Exception as exc:
            raise RuntimeError("FormantDetector.m_run failed") from exc
        finally:
            pass

    def __m_run_hop(self, network: SpeechNetwork) -> bool:
        """Advance the frame by one hop and store features and decision."""
        try:
            hop = self.__m_hop.shape[0]
            self.__m_frame[:-hop] = self.__m_frame[hop:]
            self.__m_frame[-hop:] = self.__m_hop
            if self.__m_hop_count >= K.MAX_HOPS_PER_BLOCK:
                return False
            features = self.__m_features[self.__m_hop_count]
            usable = self.__m_analyzer.m_process_into(self.__m_frame, features)
            decision = self.__m_decisions[self.__m_hop_count]
            if not usable or not network.m_step_into(features, self.__m_raw):
                features.fill(0.0)
                decision.m_close()  # unusable audio never opens the gate
            else:
                decision.m_update(self.__m_raw)
            self.__m_hop_count += 1
            return True
        except Exception:
            raise
        finally:
            pass

    def m_get_decision(self, hop_index: int) -> FormantDecision:
        """Return the decision of one hop of the last block (live object, do not keep)."""
        try:
            return self.__m_decisions[hop_index]
        except Exception as exc:
            raise IndexError(f"No hop {hop_index} in the last block") from exc
        finally:
            pass

    def m_get_features(self, hop_index: int) -> np.ndarray:
        """Return the 16 band levels of one hop of the last block (live view, do not keep)."""
        try:
            return self.__m_features[hop_index]
        except Exception as exc:
            raise IndexError(f"No hop {hop_index} in the last block") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear buffered audio, the noise floor and the network's memory."""
        try:
            self.__m_resampler.m_reset()
            self.__m_framer.m_reset()
            self.__m_analyzer.m_reset()
            self.__m_frame.fill(0.0)
            self.__m_hop_count = 0
            return self.__m_network is None or self.__m_network.m_reset()
        except Exception:
            return False
        finally:
            pass
