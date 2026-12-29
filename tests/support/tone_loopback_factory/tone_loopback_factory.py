"""Factory opening a fresh ToneLoopbackStream per retarget (two mock render endpoints)."""

from src.audio import ILoopbackStream, ILoopbackStreamFactory, LoopbackDeviceInfo
from src.dsp_core import ServiceResult
from tests.support.tone_loopback_stream import ToneLoopbackStream


class ToneLoopbackFactory(ILoopbackStreamFactory):
    """Lists two render endpoints and opens a new paced tone stream on every open."""

    ENDPOINT_A: str = "{tone-spk-a}"
    ENDPOINT_B: str = "{tone-spk-b}"

    def m_list_render_devices(self) -> ServiceResult[list[LoopbackDeviceInfo]]:
        """Return the two tone endpoints."""
        try:
            return ServiceResult.s_Ok(
                [
                    LoopbackDeviceInfo(ToneLoopbackFactory.ENDPOINT_A, "Tone A", 48000, 2, True),
                    LoopbackDeviceInfo(ToneLoopbackFactory.ENDPOINT_B, "Tone B", 48000, 2, False),
                ]
            )
        except Exception:
            raise
        finally:
            pass

    def m_open_loopback(self, endpoint_id: str) -> ServiceResult[ILoopbackStream]:
        """Return a new paced tone stream."""
        try:
            _ = endpoint_id
            return ServiceResult.s_Ok(ToneLoopbackStream(), "Tone loopback opened")
        except Exception:
            raise
        finally:
            pass
