"""Host API normalization and direction classification helpers for DeviceDiscoveryService."""

from src.audio.device_json_keys import DeviceJsonKeys
from src.audio.enums import AudioDeviceDirection, HostApiType


def Audio_Select_Preferred_Host_Api_Index(
    host_apis: list[dict[str, object]],
    preferred_api: HostApiType,
) -> tuple[int | None, str]:
    """Return index and name of the preferred sound system.

    Without it (Linux, Mac) the index is None, which lists the devices of every sound system, and
    the name holds all of them.
    """
    try:
        target = preferred_api.value.lower()
        for idx, api in enumerate(host_apis):
            name = str(api.get(DeviceJsonKeys.NAME, ""))
            if name.lower() == target:
                return (idx, name)
        names = [str(api.get(DeviceJsonKeys.NAME, HostApiType.OTHER.value)) for api in host_apis]
        return (None, ", ".join(names) or HostApiType.OTHER.value)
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
