"""What the spectrum stream needs from the analyzer."""

from abc import ABC, abstractmethod

from src.visualizer.spectrum_frame import SpectrumFrame


class ISpectrumSource(ABC):
    """A source of spectrum pictures that works only between m_start and m_stop."""

    @abstractmethod
    def m_start(self) -> bool:
        """Start listening to the audio (the first viewer arrived)."""
        raise NotImplementedError

    @abstractmethod
    def m_stop(self) -> bool:
        """Stop listening to the audio (the last viewer left)."""
        raise NotImplementedError

    @abstractmethod
    def m_next_frame(self) -> SpectrumFrame | None:
        """Return the picture of this moment, None when there is none; raise on failure."""
        raise NotImplementedError
