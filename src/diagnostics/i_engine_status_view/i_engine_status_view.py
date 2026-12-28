"""What the diagnostics read from the engine."""

from __future__ import annotations

from abc import abstractmethod
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from src.audio import AudioEngineConfig, AudioEngineStatus
    from src.dsp_math import RingBufferMetrics


class IEngineStatusView(Protocol):
    """Structural interface satisfied by AudioEngineService; diagnostics never imports src.audio."""

    @abstractmethod
    def m_get_status(self) -> AudioEngineStatus:
        """Return the engine lifecycle status."""
        raise NotImplementedError

    @abstractmethod
    def m_get_config(self) -> AudioEngineConfig:
        """Return the active engine configuration."""
        raise NotImplementedError

    @abstractmethod
    def m_get_dsp_error_count(self) -> int:
        """Return contained node failures plus dropped blocks."""
        raise NotImplementedError

    @abstractmethod
    def m_get_last_dsp_error(self) -> str:
        """Return the most recent DSP error as one bounded line."""
        raise NotImplementedError

    @abstractmethod
    def m_get_ring_metrics(self) -> dict[str, RingBufferMetrics]:
        """Return input and monitor ring buffer diagnostics."""
        raise NotImplementedError

    @abstractmethod
    def m_is_loopback_wanted(self) -> bool:
        """Return True when speaker loopback capture is wanted, running or not."""
        raise NotImplementedError
