"""Capability: nodes that keep one neural model loaded for the whole session."""

from abc import ABC, abstractmethod
from enum import Enum

from src.dsp_core.service_result import ServiceResult


class IFixedModelNode(ABC):
    """A node whose model is chosen once; another choice needs an app restart."""

    @abstractmethod
    def m_load_engine(self) -> ServiceResult[bool]:
        """Load the model now and block until it is ready (offline runs)."""
        ...

    @abstractmethod
    def m_get_engine_id(self) -> Enum | None:
        """Return the model that is loaded, or None."""
        ...

    @abstractmethod
    def m_is_demanding(self) -> bool:
        """Return True while the loaded model is heavy enough to cost a game performance."""
        ...

    @abstractmethod
    def m_is_restart_required(self, model: str = "", device: str = "") -> bool:
        """Return True when this choice (default: the current one) is not what runs."""
        ...

    @abstractmethod
    def m_is_on_game_card(self) -> bool:
        """Return True while the model shares the graphics card with games."""
        ...
