"""Probing rates and channel count, the invalid device index and device messages."""

from typing import ClassVar


class DeviceConstants:
    """Probing rates and channel count, the invalid device index and device messages."""

    PROBE_RATES_HZ: ClassVar[tuple[int, ...]] = (48000, 44100, 16000)
    PROBE_CHANNELS: int = 1
    INVALID_DEVICE_INDEX: int = -1
    MSG_SCAN_OK: str = "Hardware audio device scan completed"
    MSG_NO_BACKEND: str = "The sound system of the computer does not answer. Restart the app"
    MSG_NO_DEVICE_RECORDS: str = "The sound devices could not be read"
    MSG_NO_DEFAULT_DEVICES: str = "The default sound devices could not be read"
    MSG_RESTART_REFUSED: str = "The sound system is not restarted: a stream is still open"
    MSG_RESTART_FAILED: str = "The sound system could not be restarted"
    MSG_SCAN_FAILED: str = "The sound devices could not be listed"
    MSG_REFRESH_FAILED: str = "Audio devices could not be refreshed; the device list is unchanged"
    MSG_ENTRY_SKIPPED: str = "A device that cannot be read is left out of the list"
    MSG_NOT_FOUND: str = "This sound device is not connected"
    MSG_NO_DEFAULT_INPUT: str = "No microphone was found. Connect one"
