"""Concrete PortAudio / WASAPI adapter backed by sounddevice."""

from contextlib import suppress
from typing import Any

from src.audio.device_constants import DeviceConstants
from src.audio.i_audio_backend_provider import IAudioBackendProvider
from src.audio.sound_device_managed_stream import SoundDeviceManagedStream
from src.win32 import WindowsComApartmentScope


class SoundDeviceBackendProvider(IAudioBackendProvider):
    """Concrete PortAudio / WASAPI adapter backed by the sounddevice package."""

    def __m_import_sounddevice(self) -> Any | None:
        """Lazily import sounddevice so environments without PortAudio degrade cleanly."""
        try:
            import sounddevice as sd

            return sd
        except Exception:
            return None
        finally:
            pass

    def m_query_host_apis(self) -> list[dict[str, object]]:
        """Return PortAudio host API records."""
        try:
            sd = self.__m_import_sounddevice()
            if sd is None:
                return []
            with WindowsComApartmentScope():
                raw_apis = sd.query_hostapis()  # type: ignore[attr-defined]
                return [dict(item) for item in raw_apis]
        except Exception:
            return []
        finally:
            pass

    def m_query_devices(self) -> list[dict[str, object]]:
        """Return PortAudio device records."""
        try:
            sd = self.__m_import_sounddevice()
            if sd is None:
                return []
            with WindowsComApartmentScope():
                raw_devs = sd.query_devices()  # type: ignore[attr-defined]
                return [dict(item) for item in raw_devs]
        except Exception:
            return []
        finally:
            pass

    def m_get_default_indices(self) -> tuple[int, int]:
        """Return PortAudio default (input, output) device indices."""
        try:
            sd = self.__m_import_sounddevice()
            if sd is None:
                return (
                    DeviceConstants.INVALID_DEVICE_INDEX,
                    DeviceConstants.INVALID_DEVICE_INDEX,
                )
            with WindowsComApartmentScope():
                pair = sd.default.device  # type: ignore[attr-defined]
                in_idx = (
                    int(pair[0]) if pair[0] is not None else DeviceConstants.INVALID_DEVICE_INDEX
                )
                out_idx = (
                    int(pair[1]) if pair[1] is not None else DeviceConstants.INVALID_DEVICE_INDEX
                )
                return (in_idx, out_idx)
        except Exception:
            return (
                DeviceConstants.INVALID_DEVICE_INDEX,
                DeviceConstants.INVALID_DEVICE_INDEX,
            )
        finally:
            pass

    def m_check_settings(
        self,
        device_index: int,
        channels: int,
        sample_rate: int,
        is_input: bool,
    ) -> bool:
        """Probe whether PortAudio accepts specified device, channel count, and rate."""
        try:
            sd = self.__m_import_sounddevice()
            if sd is None:
                return False
            with WindowsComApartmentScope():
                if is_input:
                    sd.check_input_settings(  # type: ignore[attr-defined]
                        device=device_index,
                        channels=channels,
                        samplerate=sample_rate,
                    )
                else:
                    sd.check_output_settings(  # type: ignore[attr-defined]
                        device=device_index,
                        channels=channels,
                        samplerate=sample_rate,
                    )
                return True
        except Exception:
            return False
        finally:
            pass

    def m_refresh_backend(self) -> bool:
        """Terminate and re-initialize PortAudio to pick up newly attached hardware.

        Refused while a stream is open: PortAudio would free it under its owner.
        """
        try:
            sd = self.__m_import_sounddevice()
            if sd is None:
                return False
            with SoundDeviceManagedStream.LIBRARY_LOCK, WindowsComApartmentScope():
                if SoundDeviceManagedStream.s_HasOpenStream():
                    return False
                # Fails when the last _initialize failed: PortAudio is then already down.
                with suppress(Exception):
                    sd._terminate()  # type: ignore[attr-defined]
                sd._initialize()  # type: ignore[attr-defined]
                return True
        except Exception:
            return False
        finally:
            pass
