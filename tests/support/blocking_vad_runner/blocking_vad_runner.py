"""Speech detector that hangs until the test lets it go on."""

import threading

import numpy as np

from src.dsp_nodes.speech_gate import VadModelRunner
from src.dsp_nodes.speech_gate.enums import VadBackendId


class BlockingVadRunner(VadModelRunner):
    """VadModelRunner with the Silero hop; counts the hops it finished."""

    def __init__(self) -> None:
        """Start closed."""
        try:
            self.m_open: threading.Event = threading.Event()
            self.m_entered: threading.Event = threading.Event()
            self.m_hops: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize BlockingVadRunner") from exc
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

    def m_get_hop_ms(self) -> float:
        """Return the duration of the Silero hop."""
        try:
            return 32.0
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_model_sample_rate(self) -> int:
        """Return 16 kHz."""
        try:
            return 16000
        except Exception:
            return 0
        finally:
            pass

    def m_get_hop_samples(self) -> int:
        """Return the size of the Silero hop."""
        try:
            return 512
        except Exception:
            return 0
        finally:
            pass

    def m_is_ready(self) -> bool:
        """Return True always."""
        try:
            return True
        except Exception:
            return False
        finally:
            pass

    def m_supports_singing(self) -> bool:
        """Return False always."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Nothing to clear."""
        try:
            return True
        except Exception:
            return False
        finally:
            pass

    def m_infer_into(self, hop: np.ndarray, out: np.ndarray) -> bool:
        """Wait for m_open, then report a half certain hop."""
        try:
            if hop.shape != (self.m_get_hop_samples(),):
                raise RuntimeError(f"wrong hop shape {hop.shape}")
            self.m_entered.set()
            self.m_open.wait(20.0)
            self.m_hops += 1
            out[0] = 0.5
            out[1] = np.nan
            return True
        except Exception:
            raise
        finally:
            pass
