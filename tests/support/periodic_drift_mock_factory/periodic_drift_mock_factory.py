"""Factory vending a PeriodicDriftMockStream."""

from src.audio import (
    ILoopbackStream,
    ILoopbackStreamFactory,
    LoopbackDeviceInfo,
    WasapiLoopbackConstants,
)
from src.dsp_core import ServiceResult
from tests.support.periodic_drift_mock_stream import PeriodicDriftMockStream


class PeriodicDriftMockFactory(ILoopbackStreamFactory):
    """Opens a new PeriodicDriftMockStream for its speaker; m_stream is the latest one."""

    SPEAKERS: str = "{mock-periodic}"

    def __init__(self, sample_rate: int = 48000, period_frames: int = 480) -> None:
        """Initialize PeriodicDriftMockStream with given sample rate and period."""
        try:
            self.__m_sample_rate: int = sample_rate
            self.__m_period_frames: int = period_frames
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
                        m_endpoint_id=PeriodicDriftMockFactory.SPEAKERS,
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
        """Open a new stream; an unknown endpoint is an error."""
        try:
            known = (PeriodicDriftMockFactory.SPEAKERS, WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID)
            if endpoint_id not in known:
                return ServiceResult.s_Err(f"no speaker {endpoint_id}")
            self.m_stream = PeriodicDriftMockStream(
                sample_rate=self.__m_sample_rate, period_frames=self.__m_period_frames
            )
            return ServiceResult.s_Ok(self.m_stream, "Opened periodic mock")
        except Exception:
            raise
        finally:
            pass
