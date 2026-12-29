"""WebRTC VAD (GMM) as a benchmark baseline; the package lives only in the training venv."""

from typing import Any

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.speech_gate import IVadHopScorer, VadOutputColumn
from tools.vad_training.optional_module_host import OptionalModuleHost
from tools.vad_training.vad_training_constants import VadTrainingConstants


class WebrtcVadRunner(IVadHopScorer):
    """Hop scorer: a hard 0/1 decision per 20 ms hop, no singing head."""

    MODULE: str = "webrtcvad"
    AGGRESSIVENESS: int = 2
    INT16_SCALE: float = 32767.0

    def __init__(self) -> None:
        """Start unloaded."""
        try:
            self.__m_host: OptionalModuleHost = OptionalModuleHost()
            self.__m_vad: Any = None
        except Exception as exc:
            raise RuntimeError("Failed to initialize WebrtcVadRunner") from exc
        finally:
            pass

    def m_load(self) -> ServiceResult[bool]:
        """Create the detector, or an ERROR result when webrtcvad is not installed."""
        try:
            found = self.__m_host.m_get_module(self.MODULE)
            module = found.m_get_data()
            if found.m_is_err() or module is None:
                return ServiceResult.s_Err(found.m_get_message(), StatusCode.ERROR, False)
            self.__m_vad = module.Vad(self.AGGRESSIVENESS)
            return ServiceResult.s_Ok(True, "webrtcvad loaded")
        except Exception as exc:
            return ServiceResult.s_Err(f"webrtcvad unavailable: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def m_get_hop_samples(self) -> int:
        """Return 320 (20 ms at 16 kHz)."""
        try:
            return VadTrainingConstants.HOP_SAMPLES
        except Exception:
            return 0
        finally:
            pass

    def m_infer_into(self, hop: np.ndarray, out: np.ndarray) -> bool:
        """Write 1.0 or 0.0 into out[0] and NaN into out[1]."""
        try:
            pcm = (np.clip(hop, -1.0, 1.0) * self.INT16_SCALE).astype(np.int16).tobytes()
            is_speech = self.__m_vad.is_speech(pcm, VadTrainingConstants.SAMPLE_RATE)
            out[VadOutputColumn.SPEECH] = 1.0 if is_speech else 0.0
            out[VadOutputColumn.SINGING] = np.nan
            return True
        except Exception as exc:
            raise RuntimeError(f"webrtcvad inference failed: {exc}") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Drop the adaptive noise model by creating a fresh detector."""
        try:
            return self.m_load().m_is_ok()
        except Exception:
            return False
        finally:
            pass
