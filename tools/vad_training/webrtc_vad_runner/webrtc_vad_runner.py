"""WebRTC VAD (GMM) as a benchmark baseline; the package lives only in the training venv."""

import importlib
from typing import Any

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from tools.app_log import AppLog
from tools.vad_training.vad_training_constants import VadTrainingConstants as K


class WebrtcVadRunner:
    """Duck-typed VadModelRunner: a hard 0/1 decision per 20 ms hop, no singing head."""

    MODULE: str = "webrtcvad"
    AGGRESSIVENESS: int = 2
    INT16_SCALE: float = 32767.0

    def __init__(self) -> None:
        """Start unloaded."""
        try:
            self.__m_vad: Any = None
        except Exception as exc:
            raise RuntimeError("Failed to initialize WebrtcVadRunner") from exc
        finally:
            pass

    def m_load(self) -> ServiceResult[bool]:
        """Create the detector, or an ERROR result when webrtcvad is not installed."""
        try:
            module = importlib.import_module(self.MODULE)
            self.__m_vad = module.Vad(self.AGGRESSIVENESS)
            return ServiceResult.s_Ok(True, "webrtcvad loaded")
        except Exception as exc:
            AppLog.s_Failed(exc)
            return ServiceResult.s_Err(f"webrtcvad unavailable: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def m_get_hop_samples(self) -> int:
        """Return 320 (20 ms at 16 kHz)."""
        try:
            return K.HOP_SAMPLES
        except Exception as exc:
            return AppLog.s_Handled(exc, 0)
        finally:
            pass

    def m_infer_into(self, hop: np.ndarray, out: np.ndarray) -> bool:
        """Write 1.0 or 0.0 into out[0] and NaN into out[1]."""
        try:
            pcm = (np.clip(hop, -1.0, 1.0) * self.INT16_SCALE).astype(np.int16).tobytes()
            out[0] = 1.0 if self.__m_vad.is_speech(pcm, K.SAMPLE_RATE) else 0.0
            out[1] = np.nan
            return True
        except Exception as exc:
            raise RuntimeError(f"webrtcvad inference failed: {exc}") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Drop the adaptive noise model by creating a fresh detector."""
        try:
            return self.m_load().m_is_ok()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
