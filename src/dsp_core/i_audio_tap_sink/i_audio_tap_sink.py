"""Audio-thread sink receiving the output of a node (debug captures, live spectrum)."""

from abc import ABC, abstractmethod

import numpy as np


class IAudioTapSink(ABC):
    """Implementations must not allocate, lock or block: they run on the audio thread.

    Within one block the raw input is offered first, then every node in processing order. A node
    never changes its input, so the block offered before a node stays what that node received.
    """

    @abstractmethod
    def m_is_armed(self) -> bool:
        """Return True when a capture is waiting for audio (plain flag read, once per block)."""
        raise NotImplementedError

    @abstractmethod
    def m_offer(self, tap_id: str, block: np.ndarray) -> bool:
        """Copy the block into preallocated storage when tap_id is part of the active capture."""
        raise NotImplementedError
