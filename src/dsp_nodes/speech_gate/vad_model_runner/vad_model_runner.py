"""Abstract per-hop speech detector backend (Silero ONNX, heuristic, ResonantVAD-CNN)."""

from abc import ABC, abstractmethod
from typing import ClassVar

import numpy as np

from src.dsp_math import DspUnitConverter
from src.dsp_nodes.speech_gate.enums import VadBackendId
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants


class VadModelRunner(ABC):
    """Stateful detector consuming fixed 16 kHz hops; never raises from m_infer_into."""

    BACKEND_ID: ClassVar[VadBackendId]  # the backend identity
    MODEL_SAMPLE_RATE: ClassVar[int] = SpeechGateConstants.MODEL_SAMPLE_RATE  # input rate
    HOP_SAMPLES: ClassVar[int]  # hop length in model-rate samples
    HAS_SINGING_HEAD: ClassVar[bool] = False  # out[1] carries a real singing probability

    def m_get_backend_id(self) -> VadBackendId:
        """Return the backend identity."""
        try:
            return self.BACKEND_ID
        except Exception as exc:
            raise RuntimeError(f"{type(self).__name__} has no backend id") from exc
        finally:
            pass

    def m_get_model_sample_rate(self) -> int:
        """Return the model input rate in Hz."""
        try:
            return self.MODEL_SAMPLE_RATE
        except Exception:
            return 0
        finally:
            pass

    def m_get_hop_samples(self) -> int:
        """Return the hop length in model-rate samples."""
        try:
            return self.HOP_SAMPLES
        except Exception:
            return 0
        finally:
            pass

    def m_supports_singing(self) -> bool:
        """Return True when out[1] carries a real singing probability."""
        try:
            return self.HAS_SINGING_HEAD
        except Exception:
            return False
        finally:
            pass

    def m_get_hop_ms(self) -> float:
        """Return the hop duration in milliseconds."""
        try:
            return DspUnitConverter.s_SamplesToMs(
                self.m_get_hop_samples(), self.m_get_model_sample_rate()
            )
        except Exception:
            return 0.0
        finally:
            pass

    @abstractmethod
    def m_is_ready(self) -> bool:
        """Return True when the backend can infer (model loaded)."""
        ...

    @abstractmethod
    def m_infer_into(self, hop: np.ndarray, out: np.ndarray) -> bool:
        """Write out[0] = P(speech), out[1] = P(singing) or NaN for one hop."""
        ...

    @abstractmethod
    def m_reset(self) -> bool:
        """Clear recurrent state and context."""
        ...
