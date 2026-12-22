"""Contract of one denoise model on one device."""

from abc import ABC, abstractmethod

import numpy as np

from src.dsp_core import ServiceResult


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

    @abstractmethod
    def m_reset(self) -> bool:
        """Fresh recurrent state."""

    @abstractmethod
    def m_close(self) -> bool:
        """Release the session or process."""
