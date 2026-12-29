"""Name lookup for the captured speaker."""

from src.audio.loopback_device_info import LoopbackDeviceInfo
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants


def Audio_Resolve_Friendly_Name(devices: list[LoopbackDeviceInfo], endpoint_id: str) -> str:
    """Resolve user-friendly device label from discovered render endpoints."""
    try:
        for dev in devices:
            if endpoint_id == WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID and dev.m_is_default():
                return dev.m_get_name()
            if dev.m_get_endpoint_id() == endpoint_id:
                return dev.m_get_name()
        return WasapiLoopbackConstants.DEFAULT_FRIENDLY_NAME
    except Exception:
        return WasapiLoopbackConstants.DEFAULT_FRIENDLY_NAME
    finally:
        pass
