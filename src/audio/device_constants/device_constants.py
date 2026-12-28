"""Encapsulated probing rates, channel limits, and host API priority constants."""

from typing import ClassVar

from src.audio.enums import HostApiType


class DeviceConstants:
    """Encapsulated probing rates, channel limits, and host API priority constants."""

    PROBE_RATES_HZ: ClassVar[tuple[int, ...]] = (48000, 44100, 16000)
    PREFERRED_HOST_API: str = HostApiType.WASAPI.value
    PROBE_CHANNELS: int = 1
    DEFAULT_SAMPLE_RATE_FALLBACK: int = 48000
    INVALID_DEVICE_INDEX: int = -1
    ROUTE_DEVICES: str = "/api/devices"
    MSG_SCAN_OK: str = "Hardware audio device scan completed"
    MSG_NO_BACKEND: str = "Audio backend sounddevice is unavailable"
    MSG_REFRESH_FAILED: str = "Audio devices could not be refreshed; the device list is unchanged"
    MSG_NOT_FOUND: str = "Audio device not found"
    MSG_NO_DEFAULT_INPUT: str = "No default input device available"
