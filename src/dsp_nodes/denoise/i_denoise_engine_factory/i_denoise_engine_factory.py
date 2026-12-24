"""Contract of whatever decides which denoise model runs where, and builds it."""

from abc import ABC, abstractmethod

from src.dsp_core import ServiceResult
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine
from src.dsp_nodes.denoise.denoise_engine_choice import DenoiseEngineChoice
from src.dsp_nodes.denoise.denoise_speed_check import DenoiseSpeedCheck


class IDenoiseEngineFactory(ABC):
    """What the node and its loader need; tests script it."""

    @abstractmethod
    def m_plan(self, model: str, device: str) -> ServiceResult[tuple[DenoiseEngineChoice, ...]]:
        """Return what to try at startup, best first."""

    @abstractmethod
    def m_create(self, choice: DenoiseEngineChoice) -> ServiceResult[DenoiseEngine]:
        """Build (not start) the engine of a choice."""

    @abstractmethod
    def m_create_speed_check(self) -> DenoiseSpeedCheck:
        """Return the startup timer."""
