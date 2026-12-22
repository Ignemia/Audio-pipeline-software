"""Child-side callback of a SharedHopChannel."""

from abc import ABC, abstractmethod

import numpy as np


class IHopHandler(ABC):
    """Turns one input hop into one output hop, inside the child process."""

    @abstractmethod
    def m_handle(self, hop_in: np.ndarray, hop_out: np.ndarray) -> bool:
        """Fill hop_out; False marks the channel as failed."""

    @abstractmethod
    def m_reset(self) -> bool:
        """Start a fresh stream."""
