"""Capability: nodes consuming a far-end reference."""

from abc import ABC, abstractmethod

import numpy as np


class IReferenceAwareNode(ABC):
    """Abstract interface for DSP nodes consuming a non-blocking far-end speaker reference."""

    @abstractmethod
    def m_set_reference_buffer(self, ref_buffer: np.ndarray, has_signal: bool) -> bool:
        """Bind far-end speaker reference slice for the upcoming m_process_core() call."""
        ...

    @abstractmethod
    def m_has_reference_signal(self) -> bool:
        """Return True if the active reference slice contains non-silent speaker audio."""
        ...
