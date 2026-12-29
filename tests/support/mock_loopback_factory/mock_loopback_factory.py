"""Factory yielding a mock render device list and MockLoopbackStream."""

from src.audio import ILoopbackStream, ILoopbackStreamFactory, LoopbackDeviceInfo
from src.dsp_core import ServiceResult
from tests.support.mock_loopback_stream import MockLoopbackStream


class MockLoopbackFactory(ILoopbackStreamFactory):
    """Factory yielding a mock render device list and MockLoopbackStream."""

    def __init__(self, sample_rate: int = 48000, period_frames: int = 0) -> None:
        """Create underlying MockLoopbackStream at ``sample_rate`` with ``period_frames``."""
        try:
            self.m_stream: MockLoopbackStream = MockLoopbackStream(
                sample_rate=sample_rate, period_frames=period_frames
            )
        except Exception:
            raise
        finally:
            pass

    def m_list_render_devices(self) -> list[LoopbackDeviceInfo]:
        """Return deterministic list of two virtual render devices."""
        try:
            return [
                LoopbackDeviceInfo(
                    endpoint_id="{mock-spk-1}",
                    name="Mock Desktop Speakers",
                    sample_rate=48000,
                    channels=2,
                    is_default=True,
                ),
                LoopbackDeviceInfo(
                    endpoint_id="{mock-hp-2}",
                    name="Mock USB Headphones",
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
        """Return ServiceResult wrapping the mock loopback stream."""
        try:
            _ = endpoint_id
            return ServiceResult.s_Ok(self.m_stream, "Mock loopback opened")
        except Exception:
            raise
        finally:
            pass
