"""Factory vending a PeriodicDriftMockStream."""

from src.audio import ILoopbackStream, ILoopbackStreamFactory, LoopbackDeviceInfo
from src.dsp_core import ServiceResult
from tests.support.periodic_drift_mock_stream import PeriodicDriftMockStream


class PeriodicDriftMockFactory(ILoopbackStreamFactory):
    """Factory vending a PeriodicDriftMockStream."""

    def __init__(self, sample_rate: int = 48000, period_frames: int = 480) -> None:
        """Initialize PeriodicDriftMockStream with given sample rate and period."""
        try:
            self.m_stream: PeriodicDriftMockStream = PeriodicDriftMockStream(
                sample_rate=sample_rate,
                period_frames=period_frames,
            )
        except Exception:
            raise
        finally:
            pass

    def m_list_render_devices(self) -> ServiceResult[list[LoopbackDeviceInfo]]:
        """Return periodic USB speaker render device descriptor."""
        try:
            return ServiceResult.s_Ok(
                [
                    LoopbackDeviceInfo(
                        m_endpoint_id="{mock-periodic}",
                        m_name="Mock Periodic USB Speakers",
                        m_sample_rate=self.m_stream.m_get_native_sample_rate(),
                        m_channels=2,
                        m_is_default=True,
                    )
                ]
            )
        except Exception:
            raise
        finally:
            pass

    def m_open_loopback(self, endpoint_id: str) -> ServiceResult[ILoopbackStream]:
        """Open mock loopback stream."""
        try:
            _ = endpoint_id
            return ServiceResult.s_Ok(self.m_stream, "Opened periodic mock")
        except Exception:
            raise
        finally:
            pass
