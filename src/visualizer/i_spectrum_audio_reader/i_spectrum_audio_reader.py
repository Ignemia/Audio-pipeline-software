"""What the spectrum analyzer needs from the audio tap."""

from abc import ABC, abstractmethod

import numpy as np


class ISpectrumAudioReader(ABC):
    """Reading side of the audio before and after the equalizer; one thread reads at a time."""

    @abstractmethod
    def m_arm(self, armed: bool) -> bool:
        """Start (from now, without old audio) or stop collecting."""
        raise NotImplementedError

    @abstractmethod
    def m_flush(self) -> int:
        """Throw away everything collected so far; return the dropped samples."""
        raise NotImplementedError

    @abstractmethod
    def m_skip_to_newest(self, keep: int) -> int:
        """Drop old samples until at most keep are left; return the dropped samples."""
        raise NotImplementedError

    @abstractmethod
    def m_read_into(self, before: np.ndarray, after: np.ndarray) -> int:
        """Move the same number of samples of both sides out; return that number."""
        raise NotImplementedError

    @abstractmethod
    def m_get_block_length(self) -> int:
        """Return the length of the newest block in samples."""
        raise NotImplementedError

    @abstractmethod
    def m_get_dropped_blocks(self) -> int:
        """Return how many blocks were lost because the reader was too slow."""
        raise NotImplementedError
