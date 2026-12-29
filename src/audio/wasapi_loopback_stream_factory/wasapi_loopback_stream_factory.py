"""Production factory wrapping WasapiLoopbackEnumerator and WasapiLoopbackStream."""

from src.audio.i_loopback_stream import ILoopbackStream
from src.audio.i_loopback_stream_factory import ILoopbackStreamFactory
from src.audio.loopback_device_info import LoopbackDeviceInfo
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.audio.wasapi_loopback_enumerator import WasapiLoopbackEnumerator
from src.audio.wasapi_loopback_stream import WasapiLoopbackStream
from src.dsp_core import ServiceResult


class WasapiLoopbackStreamFactory(ILoopbackStreamFactory):
    """Production factory wrapping WasapiLoopbackEnumerator and WasapiLoopbackStream."""

    def __init__(self) -> None:
        """Initialize enumerator helper."""
        try:
            self.__m_enumerator: WasapiLoopbackEnumerator = WasapiLoopbackEnumerator()
        except Exception as exc:
            raise RuntimeError(f"Failed initializing WasapiLoopbackStreamFactory: {exc}") from exc
        finally:
            pass

    def m_list_render_devices(self) -> ServiceResult[list[LoopbackDeviceInfo]]:
        """Return available Windows speaker output endpoints, or why they cannot be read."""
        try:
            return self.__m_enumerator.m_enumerate_render_devices()
        except Exception as exc:
            return ServiceResult.s_Err(
                WasapiLoopbackConstants.MSG_SCAN_ERROR.format(error=exc), data=[]
            )
        finally:
            pass

    def m_open_loopback(self, endpoint_id: str) -> ServiceResult[ILoopbackStream]:
        """Open initialized shared-mode WASAPI loopback stream."""
        try:
            stream = WasapiLoopbackStream(endpoint_id=endpoint_id)
            open_res = stream.m_open()
            if open_res.m_is_err():
                return open_res.m_as_error()
            return ServiceResult.s_Ok(stream, WasapiLoopbackConstants.MSG_LOOPBACK_OPENED)
        except Exception as exc:
            return ServiceResult.s_Err(f"Open loopback failed: {exc}")
        finally:
            pass

    def m_get_default_endpoint_id(self) -> str:
        """Return the endpoint ID of the Windows default speaker ('' when it is unknown)."""
        try:
            return self.__m_enumerator.m_get_default_endpoint_id()
        except Exception:
            return ""
        finally:
            pass

