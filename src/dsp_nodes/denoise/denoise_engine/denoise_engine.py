"""Contract of one denoise model on one device."""

from abc import ABC, abstractmethod

import numpy as np

from src.dsp_core import ServiceResult
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants as C


class DenoiseEngine(ABC):
    """48 kHz mono, 480 samples per call. Called only from the worker thread."""

    @abstractmethod
    def m_start(self) -> ServiceResult[bool]:
        """Load and warm up."""

    @abstractmethod
    def m_process_hop(self, hop_in: np.ndarray, hop_out: np.ndarray) -> bool:
        """Fill hop_out; False means late or faulted."""

    @abstractmethod
    def m_get_core_latency_samples(self) -> int:
        """Samples between the input and output streams."""

    @abstractmethod
    def m_is_alive(self) -> bool:
        """False once the engine has died and needs a restart."""

    def m_get_period_ms(self) -> float:
        """Return how much sound the model works on at once; longer for models that pair hops."""
        try:
            return C.HOP_MS
        except Exception:
            return 0.0
        finally:
            pass

    def m_uses_gpu(self) -> bool:
        """Return True when the engine runs on the graphics card."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_get_process_handle(self) -> int | None:
        """Return the process doing the GPU work; None is this process."""
        try:
            return None
        except Exception:
            return None
        finally:
            pass

    @abstractmethod
    def m_reset(self) -> bool:
        """Fresh recurrent state."""

    @abstractmethod
    def m_close(self) -> bool:
        """Release the session or process."""
