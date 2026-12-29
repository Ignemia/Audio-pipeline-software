"""Speaker capture factory with two render endpoints whose open or start can be refused."""

from src.audio import (
    ILoopbackStream,
    ILoopbackStreamFactory,
    LoopbackDeviceInfo,
    WasapiLoopbackConstants,
)
from src.dsp_core import ServiceResult
from tests.support.mock_loopback_stream import MockLoopbackStream


class MockLoopbackFactory(ILoopbackStreamFactory):
    """Opens a new MockLoopbackStream for a known endpoint; m_stream is the latest one."""

    SPEAKERS: str = "{mock-render-spk}"
    INTERFACE: str = "{mock-render-usb}"

    def __init__(self, sample_rate: int = 48000, period_frames: int = 480) -> None:
        """Streams run at ``sample_rate`` and deliver ``period_frames`` at a time."""
        try:
            self.m_can_open: bool = True
            self.m_can_start: bool = True
            self.__m_sample_rate: int = sample_rate
            self.__m_period_frames: int = period_frames
            self.m_stream: MockLoopbackStream = MockLoopbackStream(sample_rate, period_frames)
        except Exception:
            raise
        finally:
            pass

    def m_list_render_devices(self) -> ServiceResult[list[LoopbackDeviceInfo]]:
        """Return the two virtual render devices."""
        try:
            return ServiceResult.s_Ok(
                [
                    LoopbackDeviceInfo(
                        m_endpoint_id=MockLoopbackFactory.SPEAKERS,
                        m_name="Mock Desk Speakers",
                        m_sample_rate=48000,
                        m_channels=2,
                        m_is_default=True,
                    ),
                    LoopbackDeviceInfo(
                        m_endpoint_id=MockLoopbackFactory.INTERFACE,
                        m_name="Mock Studio Interface",
                        m_sample_rate=48000,
                        m_channels=2,
                        m_is_default=False,
                    ),
                ]
            )
        except Exception:
            raise
        finally:
            pass

    def m_get_default_endpoint_id(self) -> str:
        """Return the default speaker."""
        try:
            return MockLoopbackFactory.SPEAKERS
        except Exception:
            raise
        finally:
            pass

    def m_open_loopback(self, endpoint_id: str) -> ServiceResult[ILoopbackStream]:
        """Open a new stream; an unknown endpoint or a refused open is an error."""
        try:
            known = (
                MockLoopbackFactory.SPEAKERS,
                MockLoopbackFactory.INTERFACE,
                WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID,
            )
            if not self.m_can_open or endpoint_id not in known:
                return ServiceResult.s_Err(f"no speaker {endpoint_id}")
            self.m_stream = MockLoopbackStream(
                self.__m_sample_rate, self.__m_period_frames, self.m_can_start
            )
            return ServiceResult.s_Ok(self.m_stream, "Mock loopback opened")
        except Exception:
            raise
        finally:
            pass
