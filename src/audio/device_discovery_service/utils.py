"""Host API normalization and direction classification helpers for DeviceDiscoveryService."""

from src.audio.device_json_keys import DeviceJsonKeys
from src.audio.enums import AudioDeviceDirection, HostApiType


def Audio_Normalize_Host_Api(raw_name: str) -> HostApiType:
    """Map raw PortAudio host API string to HostApiType enum."""
    try:
        lowered = raw_name.lower()
        for member in HostApiType:
            if member.value.lower() == lowered:
                return member
        return HostApiType.OTHER
    except Exception:
        return HostApiType.OTHER
    finally:
        pass


def Audio_Select_Preferred_Host_Api_Index(
    host_apis: list[dict[str, object]],
    preferred_api: HostApiType,
) -> tuple[int | None, str]:
    """Return preferred host API index if present, else fall back to first available."""
    try:
        target = preferred_api.value.lower()
        for idx, api in enumerate(host_apis):
            name = str(api.get(DeviceJsonKeys.NAME, ""))
            if name.lower() == target:
                return (idx, name)
        if host_apis:
            return (None, str(host_apis[0].get(DeviceJsonKeys.NAME, HostApiType.OTHER.value)))
        return (None, HostApiType.OTHER.value)
    except Exception:
        return (None, HostApiType.OTHER.value)
    finally:
        pass


def Audio_Classify_Direction(max_in: int, max_out: int) -> AudioDeviceDirection:
    """Classify endpoint direction based on input/output channel capacities."""
    try:
        if max_in > 0 and max_out > 0:
            return AudioDeviceDirection.DUPLEX
        if max_in > 0:
            return AudioDeviceDirection.INPUT
        return AudioDeviceDirection.OUTPUT
    except Exception:
        return AudioDeviceDirection.OUTPUT
    finally:
        pass
