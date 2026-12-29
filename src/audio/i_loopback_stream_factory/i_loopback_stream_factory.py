"""Abstract DIP factory enumerating speaker outputs and opening loopback streams."""

from abc import ABC, abstractmethod

from src.audio.i_loopback_stream import ILoopbackStream
from src.audio.loopback_device_info import LoopbackDeviceInfo
from src.dsp_core import ServiceResult


class ILoopbackStreamFactory(ABC):
    """Abstract factory enumerating speaker outputs and opening loopback streams."""

    @abstractmethod
    def m_list_render_devices(self) -> ServiceResult[list[LoopbackDeviceInfo]]:
        """Return available speaker playback endpoints; an error is not an empty list."""
        try:
            return ServiceResult.s_Err("Not implemented", data=[])
        except Exception:
            return ServiceResult.s_Err("Not implemented", data=[])
        finally:
            pass

    @abstractmethod
    def m_open_loopback(self, endpoint_id: str) -> ServiceResult[ILoopbackStream]:
        """Open non-blocking speaker loopback stream for endpoint_id ('default' allowed)."""
        try:
            _ = endpoint_id
            return ServiceResult.s_Err("Not implemented")
        except Exception:
            return ServiceResult.s_Err("Not implemented")
        finally:
            pass

    def m_get_default_endpoint_id(self) -> str:
        """Return the endpoint ID of the OS default speaker ('' when it is unknown)."""
        try:
            return ""
        except Exception:
            return ""
        finally:
            pass

