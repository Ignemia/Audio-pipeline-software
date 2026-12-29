"""Capability: nodes whose speech detector model can be exchanged while they run."""

from abc import ABC, abstractmethod
from collections.abc import Mapping

from src.dsp_core.i_prepared_voice_detector import IPreparedVoiceDetector
from src.dsp_core.service_result import ServiceResult


class IVoiceModelHost(ABC):
    """A node that loads a detector off the DSP thread and installs it on it."""

    @abstractmethod
    def m_prepare_vad_change(
        self, params: Mapping[str, object], from_defaults: bool = False
    ) -> bool:
        """Off the DSP thread: load what the node needs to take these settings over on it.

        Without this call the detector stays as it is while audio runs. from_defaults: the node
        is put back to its defaults before it takes them. False when the detector they ask
        for did not load.
        """
        ...

    @abstractmethod
    def m_prepare_vad_model(self, backend: str) -> IPreparedVoiceDetector | None:
        """Off the DSP thread: load a detector for backend; None when the node does not use it.

        Raises when the preparation fails; the caller logs it.
        """
        ...

    @abstractmethod
    def m_reload_vad_model(self, prepared: IPreparedVoiceDetector | None) -> ServiceResult[bool]:
        """DSP thread: install the prepared detector (never builds).

        OK when a model runs; otherwise the error tells the user why not.
        """
        ...
