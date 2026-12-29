"""Contract of whatever builds a denoise engine."""

from abc import ABC, abstractmethod

from src.dsp_core import ServiceResult
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine
from src.dsp_nodes.denoise.denoise_engine_choice import DenoiseEngineChoice


class IDenoiseEngineFactory(ABC):
    """What the qualifier needs; tests script it."""

    @abstractmethod
    def m_create(self, choice: DenoiseEngineChoice) -> ServiceResult[DenoiseEngine]:
        """Build (not start) the engine of a choice."""
