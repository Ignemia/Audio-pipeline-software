"""Capability: nodes that report the frequency response they were asked for and really have."""

from abc import ABC, abstractmethod

from src.dsp_core.service_result import ServiceResult


class IResponseCurveNode(ABC):
    """Capability: nodes that report the frequency response they were asked for and really have."""

    @abstractmethod
    def m_get_response_curve(self) -> ServiceResult[dict[str, object]]:
        """Return freqs_hz, target_db, response_db and removed ranges."""
        ...
