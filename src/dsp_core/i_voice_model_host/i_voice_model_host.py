"""Capability: nodes whose speech detector model can be exchanged while they run."""

from abc import ABC, abstractmethod

from src.dsp_core.i_prepared_voice_detector import IPreparedVoiceDetector


class IVoiceModelHost(ABC):
    """A node that loads a detector off the DSP thread and installs it on it."""

    @abstractmethod
    def m_prepare_vad_model(self, backend: str) -> IPreparedVoiceDetector | None:
        """Off the DSP thread: load a detector for backend; None when the node does not use it."""
        ...

    @abstractmethod
    def m_reload_vad_model(self, prepared: IPreparedVoiceDetector | None) -> bool:
        """DSP thread: install the prepared detector (never builds); True when it runs."""
        ...
