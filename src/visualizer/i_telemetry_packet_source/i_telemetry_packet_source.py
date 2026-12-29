"""Read-only source of the newest telemetry packet (readers depend on this only)."""

from abc import ABC, abstractmethod

from src.dsp_core import ServiceResult
from src.visualizer.pipeline_telemetry_packet import PipelineTelemetryPacket


class ITelemetryPacketSource(ABC):
    """Read-only source of the newest telemetry packet; multiple readers are safe."""

    @abstractmethod
    def m_get_latest(self) -> ServiceResult[PipelineTelemetryPacket]:
        """Return the newest packet (a NO_DATA result when none yet)."""
        raise NotImplementedError
