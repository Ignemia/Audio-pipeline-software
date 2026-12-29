"""Model-free VadModelRunner test double that plays a scripted probability sequence."""

import numpy as np

from src.dsp_nodes.speech_gate import VadModelRunner
from src.dsp_nodes.speech_gate.enums import VadBackendId


class ScriptedVadRunner(VadModelRunner):
    """VadModelRunner that reports scripted probabilities; it stands where Silero stands.

    Optional second head (P(singing)), fault injection (raise at a hop), NaN injection and a
    not-ready flag make every node test deterministic and independent of onnxruntime.
    """

    def __init__(
        self,
        speech: np.ndarray,
        hop_samples: int = 320,
        singing: np.ndarray | None = None,
        fail_at_hop: int = -1,
        nan_at_hop: int = -1,
        ready: bool = True,
    ) -> None:
        """Store script and injection settings."""
        try:
            self.m_speech: np.ndarray = speech.astype(np.float32)
            self.m_singing: np.ndarray | None = singing
            self.m_hop_samples: int = hop_samples
            self.m_fail_at_hop: int = fail_at_hop
            self.m_nan_at_hop: int = nan_at_hop
            self.m_ready: bool = ready
            self.m_index: int = 0
            self.m_calls: int = 0
        except Exception:
            raise
        finally:
            pass

    def m_get_backend_id(self) -> VadBackendId:
        """Return SILERO_ONNX, the backend this stands in for."""
        try:
            return VadBackendId.SILERO_ONNX
        except Exception:
            return VadBackendId.SILERO_ONNX
        finally:
            pass

    def m_get_model_sample_rate(self) -> int:
        """Return model rate (16 kHz)."""
        try:
            return 16000
        except Exception:
            return 0
        finally:
            pass

    def m_get_hop_samples(self) -> int:
        """Return hop length in model-rate samples."""
        try:
            return self.m_hop_samples
        except Exception:
            return 0
        finally:
            pass

    def m_get_hop_ms(self) -> float:
        """Return hop duration in milliseconds."""
        try:
            return 1000.0 * self.m_hop_samples / 16000.0
        except Exception:
            return 0.0
        finally:
            pass

    def m_is_ready(self) -> bool:
        """Return scripted readiness."""
        try:
            return self.m_ready
        except Exception:
            return False
        finally:
            pass

    def m_supports_singing(self) -> bool:
        """Return True when a singing head was scripted."""
        try:
            return self.m_singing is not None
        except Exception:
            return False
        finally:
            pass

    def m_infer_into(self, hop: np.ndarray, out: np.ndarray) -> bool:
        """Write scripted P(speech) / P(singing) for the next hop (last value is held)."""
        try:
            if hop.shape != (self.m_hop_samples,):
                raise RuntimeError(f"wrong hop shape {hop.shape}")
            i = self.m_index
            self.m_calls += 1
            if i == self.m_fail_at_hop:
                raise RuntimeError("scripted runner fault")
            last = self.m_speech.shape[0] - 1
            p = float(self.m_speech[min(i, last)])
            out[0] = float("nan") if i == self.m_nan_at_hop else p
            if self.m_singing is not None:
                out[1] = float(self.m_singing[min(i, self.m_singing.shape[0] - 1)])
            else:
                out[1] = float("nan")
            self.m_index = i + 1
            return True
        except Exception:
            raise
        finally:
            pass

    def m_reset(self) -> bool:
        """Rewind the script."""
        try:
            self.m_index = 0
            return True
        except Exception:
            return False
        finally:
            pass
