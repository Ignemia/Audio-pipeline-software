"""Deterministic loopback endpoint factory yielding two playback render targets."""

from src.audio import ILoopbackStream, ILoopbackStreamFactory, LoopbackDeviceInfo
from src.dsp_core import ServiceResult
from tests.support.api_mock_loopback_stream import ApiMockLoopbackStream


class ApiMockLoopbackFactory(ILoopbackStreamFactory):
    """Deterministic loopback endpoint factory yielding two playback render targets."""

    def __init__(self) -> None:
        """Initialize mock loopback stream."""
        try:
            self.__m_stream: ApiMockLoopbackStream = ApiMockLoopbackStream()
        except Exception:
            raise
        finally:
            pass

    def m_list_render_devices(self) -> list[LoopbackDeviceInfo]:
        """Return deterministic playback devices."""
        try:
            return [
                LoopbackDeviceInfo(
                    endpoint_id="{mock-render-spk}",
                    name="Mock Desk Speakers",
                    sample_rate=48000,
                    channels=2,
                    is_default=True,
                ),
                LoopbackDeviceInfo(
                    endpoint_id="{mock-render-usb}",
                    name="Mock Studio Interface",
                    sample_rate=48000,
                    channels=2,
                    is_default=False,
                ),
            ]
        except Exception:
            raise
        finally:
            pass

    def m_open_loopback(self, endpoint_id: str) -> ServiceResult[ILoopbackStream]:
        """Return deterministic mock loopback stream."""
        try:
            _ = endpoint_id
            return ServiceResult.s_Ok(self.__m_stream, "Opened")
        except Exception:
            raise
        finally:
            pass
