"""Contract of whatever decides which denoise model runs where."""

from abc import ABC, abstractmethod

from src.dsp_core import ServiceResult
from src.dsp_nodes.denoise.denoise_engine_choice import DenoiseEngineChoice


class IDenoiseEnginePlanner(ABC):
    """What the loader asks before anything is built; tests script it."""

    @abstractmethod
    def m_plan(self, model: str, device: str) -> ServiceResult[tuple[DenoiseEngineChoice, ...]]:
        """Return what to try at startup, best first."""
