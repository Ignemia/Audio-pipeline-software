"""Concrete PortAudio / WASAPI adapter backed by sounddevice."""

from contextlib import suppress

from src.audio.device_constants import DeviceConstants
from src.audio.i_audio_backend_provider import IAudioBackendProvider
from src.audio.port_audio_library import PortAudioLibrary
from src.audio.sound_device_managed_stream import SoundDeviceManagedStream
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import ServiceResult
from src.win32 import WindowsComApartmentScope


class SoundDeviceBackendProvider(IAudioBackendProvider):
    """Concrete PortAudio / WASAPI adapter backed by the sounddevice package.

    Every call into PortAudio holds PortAudioLibrary.LOCK: a query never reads the device lists
    while a restart ends and starts the library.
    """

    def __init__(self) -> None:
        """Reach PortAudio through the shared late import."""
        try:
            self.__m_library: PortAudioLibrary = PortAudioLibrary()
        except Exception as exc:
            raise RuntimeError(f"Failed initializing SoundDeviceBackendProvider: {exc}") from exc
        finally:
            pass

    def m_query_host_apis(self) -> list[dict[str, object]]:
        """Return PortAudio host API records."""
        try:
            sd = self.__m_library.m_load()
            with PortAudioLibrary.LOCK, WindowsComApartmentScope():
                raw_apis = sd.query_hostapis()
                return [dict(item) for item in raw_apis]
        except Exception as exc:
            RuntimeLog.s_Error(DeviceConstants.MSG_NO_BACKEND, RuntimeEventCategory.DEVICE, exc=exc)
            return []
        finally:
            pass

    def m_query_devices(self) -> ServiceResult[list[dict[str, object]]]:
        """Return PortAudio device records; an error when they cannot be read."""
        try:
            sd = self.__m_library.m_load()
            with PortAudioLibrary.LOCK, WindowsComApartmentScope():
                raw_devs = sd.query_devices()
                return ServiceResult.s_Ok([dict(item) for item in raw_devs])
        except Exception as exc:
            RuntimeLog.s_Error(
                DeviceConstants.MSG_NO_DEVICE_RECORDS, RuntimeEventCategory.DEVICE, exc=exc
            )
            return ServiceResult.s_Err(DeviceConstants.MSG_NO_DEVICE_RECORDS)
        finally:
            pass

    def m_get_default_indices(self) -> tuple[int, int]:
        """Return PortAudio default (input, output) device indices."""
        try:
            sd = self.__m_library.m_load()
            with PortAudioLibrary.LOCK, WindowsComApartmentScope():
                pair = sd.default.device
                in_idx = (
                    int(pair[0]) if pair[0] is not None else DeviceConstants.INVALID_DEVICE_INDEX
                )
                out_idx = (
                    int(pair[1]) if pair[1] is not None else DeviceConstants.INVALID_DEVICE_INDEX
                )
                return (in_idx, out_idx)
        except Exception as exc:
            RuntimeLog.s_Error(
                DeviceConstants.MSG_NO_DEFAULT_DEVICES, RuntimeEventCategory.DEVICE, exc=exc
            )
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
            sd = self.__m_library.m_load()
            with PortAudioLibrary.LOCK, WindowsComApartmentScope():
                if is_input:
                    sd.check_input_settings(
                        device=device_index,
                        channels=channels,
                        samplerate=sample_rate,
                    )
                else:
                    sd.check_output_settings(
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
            sd = self.__m_library.m_load()
            with PortAudioLibrary.LOCK, WindowsComApartmentScope():
                if SoundDeviceManagedStream.s_HasOpenStream():
                    RuntimeLog.s_Warning(
                        DeviceConstants.MSG_RESTART_REFUSED, RuntimeEventCategory.DEVICE
                    )
                    return False
                # Fails when the last _initialize failed: PortAudio is then already down.
                with suppress(Exception):
                    sd._terminate()
                sd._initialize()
                return True
        except Exception as exc:
            RuntimeLog.s_Error(
                DeviceConstants.MSG_RESTART_FAILED, RuntimeEventCategory.DEVICE, exc=exc
            )
            return False
        finally:
            pass
