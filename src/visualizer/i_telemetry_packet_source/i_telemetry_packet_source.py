"""Read-only source of the newest telemetry packet (DIP boundary for stream consumers)."""

from abc import ABC, abstractmethod

from src.dsp_core import ServiceResult
from src.visualizer.pipeline_telemetry_packet import PipelineTelemetryPacket


class ITelemetryPacketSource(ABC):
    """Read-only source of the newest telemetry packet; multiple readers are safe."""

    @abstractmethod
    def m_pop_latest(self) -> ServiceResult[PipelineTelemetryPacket]:
        """Return the newest packet without consuming it (WARNING result when none yet)."""
        raise NotImplementedError
