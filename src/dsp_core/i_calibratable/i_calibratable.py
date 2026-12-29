"""Capability: nodes that can measure their environment and propose parameter values."""

from abc import ABC, abstractmethod

from src.dsp_core.calibration_result import CalibrationResult
from src.dsp_core.service_result import ServiceResult


class ICalibratable(ABC):
    """A node supporting non-blocking room/environment calibration."""

    @abstractmethod
    def m_get_default_calibration_ms(self) -> float:
        """Return how long a calibration measures when the caller names no length."""
        ...

    @abstractmethod
    def m_start_calibration(self, duration_ms: float) -> ServiceResult[bool]:
        """Validate duration_ms and begin non-blocking calibration."""
        ...

    @abstractmethod
    def m_is_calibrating(self) -> bool:
        """Return True while a calibration measures."""
        ...

    @abstractmethod
    def m_consume_calibration_result(self) -> CalibrationResult | None:
        """Return and clear a newly completed calibration result, or None."""
        ...
