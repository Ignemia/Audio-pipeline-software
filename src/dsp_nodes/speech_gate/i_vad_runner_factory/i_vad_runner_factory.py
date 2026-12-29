"""Contract of whatever builds a speech detector."""

from abc import ABC, abstractmethod

from src.dsp_core import ServiceResult
from src.dsp_nodes.speech_gate.enums import VadBackendId
from src.dsp_nodes.speech_gate.vad_model_runner import VadModelRunner


class IVadRunnerFactory(ABC):
    """What the decision engine and the teacher labeler need; tests can script it."""

    @abstractmethod
    def m_create(
        self, backend: VadBackendId | None, model_path: str
    ) -> ServiceResult[VadModelRunner]:
        """Return a ready runner, or an error."""

    @abstractmethod
    def m_create_with_fallback(
        self, backend: VadBackendId | None, model_path: str
    ) -> VadModelRunner:
        """Return the requested runner, or one that stands in for it."""
