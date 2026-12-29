"""Common face of the places Inworld can be installed in."""

from abc import ABC, abstractmethod

from src.dsp_core import ServiceResult
from src.dsp_inference.inworld_runtime_state import InworldRuntimeState


class IInworldRuntimeLocator(ABC):
    """Looks for an installation; never installs or downloads."""

    @abstractmethod
    def m_probe(self) -> ServiceResult[InworldRuntimeState]:
        """Return the state of the installation."""
