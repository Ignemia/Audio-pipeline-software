"""Audio-thread sink receiving the output of a node (debug captures)."""

from abc import ABC, abstractmethod

import numpy as np


class IAudioTapSink(ABC):
    """Implementations must not allocate, lock or block: they run on the audio thread."""

    @abstractmethod
    def m_is_armed(self) -> bool:
        """Return True when a capture is waiting for audio (plain flag read, once per block)."""
        raise NotImplementedError

    @abstractmethod
    def m_offer(self, tap_id: str, block: np.ndarray) -> bool:
        """Copy the block into preallocated storage when tap_id is part of the active capture."""
        raise NotImplementedError
