"""Concrete sounddevice stream factory producing float32 PortAudio input and output streams."""

from collections.abc import Callable
from typing import Any

import numpy as np

from src.audio.audio_engine_constants import AudioEngineConstants
from src.audio.device_json_keys import DeviceJsonKeys
from src.audio.enums import HostApiType
from src.audio.i_audio_stream_factory import IAudioStreamFactory
from src.audio.i_managed_audio_stream import IManagedAudioStream
from src.audio.master_output_constants import MasterOutputConstants
from src.audio.sound_device_managed_stream import SoundDeviceManagedStream
from src.dsp_core import ServiceResult, StatusCode
from src.win32 import WindowsComApartmentScope


class SoundDeviceStreamFactory(IAudioStreamFactory):
    """Concrete sounddevice stream factory producing float32 PortAudio input and output streams."""

    def __init__(self, sounddevice_module: Any | None = None) -> None:
        """Bind optional sounddevice module override for hardware-free unit tests."""
        try:
            self.__m_sounddevice_module: Any | None = sounddevice_module
        except Exception as exc:
            raise RuntimeError(f"Failed initializing SoundDeviceStreamFactory: {exc}") from exc
        finally:
            pass

    def __m_resolve_sounddevice_module(self) -> ServiceResult[Any]:
        """Return injected sounddevice backend or lazily import sounddevice."""
        try:
            if self.__m_sounddevice_module is not None:
                return ServiceResult.s_Ok(self.__m_sounddevice_module)
            import sounddevice as sd

            return ServiceResult.s_Ok(sd)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed to import sounddevice: {exc}",
                code=StatusCode.ERROR,
            )
        finally:
            pass

    @staticmethod
    def c_QueryMaxInputChannels(sd_mod: Any, device_index: int | None) -> int:
        """Query max input channel count cleanly inside an active COM scope."""
        try:
            target_idx = device_index
            if target_idx is None:
                default_pair = sd_mod.default.device
                if default_pair and default_pair[0] is not None and int(default_pair[0]) >= 0:
                    target_idx = int(default_pair[0])
            if target_idx is None:
                return AudioEngineConstants.CHANNEL_COUNT
            dev_info = sd_mod.query_devices(target_idx)
            return int(
                dev_info.get(
                    DeviceJsonKeys.MAX_INPUT_CHANNELS, AudioEngineConstants.CHANNEL_COUNT
                )
            )
        except Exception:
            return AudioEngineConstants.CHANNEL_COUNT
        finally:
            pass

    def m_open_input_stream(
        self,
        device_index: int | None,
        sample_rate: int,
        block_size: int,
        callback: Callable[[np.ndarray, int, object, object], bool],
    ) -> ServiceResult[IManagedAudioStream]:
        """Instantiate sounddevice.InputStream with mono/stereo and host-blocksize fallbacks."""
        try:
            with SoundDeviceManagedStream.LIBRARY_LOCK, WindowsComApartmentScope():
                sd_res = self.__m_resolve_sounddevice_module()
                sd = sd_res.m_get_data()
                if sd_res.m_is_err() or sd is None:
                    return ServiceResult.s_Err(sd_res.m_get_message(), code=StatusCode.ERROR)

                max_channels = SoundDeviceStreamFactory.c_QueryMaxInputChannels(sd, device_index)
                candidates: list[tuple[int, int]] = [
                    (AudioEngineConstants.CHANNEL_COUNT, block_size),
                ]
                if max_channels >= AudioEngineConstants.FALLBACK_STEREO_CHANNELS:
                    candidates.append((AudioEngineConstants.FALLBACK_STEREO_CHANNELS, block_size))
                if block_size != AudioEngineConstants.FALLBACK_AUTO_BLOCKSIZE:
                    candidates.append(
                        (
                            AudioEngineConstants.CHANNEL_COUNT,
                            AudioEngineConstants.FALLBACK_AUTO_BLOCKSIZE,
                        )
                    )
                    if max_channels >= AudioEngineConstants.FALLBACK_STEREO_CHANNELS:
                        candidates.append(
                            (
                                AudioEngineConstants.FALLBACK_STEREO_CHANNELS,
                                AudioEngineConstants.FALLBACK_AUTO_BLOCKSIZE,
                            )
                        )

                last_exc: Exception | None = None
                for channels, blk in candidates:
                    try:
                        stream = sd.InputStream(
                            device=device_index,
                            samplerate=sample_rate,
                            blocksize=blk,
                            channels=channels,
                            dtype=AudioEngineConstants.FLOAT32_DTYPE,
                            callback=callback,
                        )
                        actual_sr = int(stream.samplerate)
                        if actual_sr != sample_rate:
                            stream.close()
                            return ServiceResult.s_Err(
                                f"Hardware sample-rate mismatch: requested {sample_rate} Hz, "
                                f"negotiated {actual_sr} Hz on device index {device_index}. "
                                "Set the Windows audio format to match the engine configuration.",
                                code=StatusCode.ERROR,
                            )
                        return ServiceResult.s_Ok(
                            SoundDeviceManagedStream(stream), "Input stream opened"
                        )
                    except Exception as exc:
                        last_exc = exc

                return ServiceResult.s_Err(
                    f"Failed to open hardware input stream: {last_exc}",
                    code=StatusCode.ERROR,
                )
        except Exception as exc:
            return ServiceResult.s_Err(f"Failed opening input stream: {exc}", code=StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_BuildOutputExtraSettings(sd_mod: Any, device_index: int) -> Any:
        """Return WasapiSettings(auto_convert=True) for WASAPI devices so shared mode resamples."""
        try:
            info = sd_mod.query_devices(device_index)
            host = sd_mod.query_hostapis(int(info.get(DeviceJsonKeys.HOST_API_RAW, 0)))
            host_name = str(host.get(DeviceJsonKeys.NAME, ""))
            if HostApiType.s_FromName(host_name) != HostApiType.WASAPI:
                return None
            return sd_mod.WasapiSettings(auto_convert=True)
        except Exception:
            return None
        finally:
            pass

    def m_open_output_stream(
        self,
        device_index: int,
        sample_rate: int,
        block_size: int,
        channels: int,
        callback: Callable[[np.ndarray, int, object, object], bool],
    ) -> ServiceResult[IManagedAudioStream]:
        """Open sounddevice.OutputStream, falling back from the requested channels to mono."""
        try:
            with SoundDeviceManagedStream.LIBRARY_LOCK, WindowsComApartmentScope():
                sd_res = self.__m_resolve_sounddevice_module()
                sd = sd_res.m_get_data()
                if sd_res.m_is_err() or sd is None:
                    return ServiceResult.s_Err(sd_res.m_get_message(), code=StatusCode.ERROR)
                extra = SoundDeviceStreamFactory.c_BuildOutputExtraSettings(sd, device_index)
                candidates = [max(1, channels)]
                if channels > MasterOutputConstants.MONO_CHANNELS:
                    candidates.append(MasterOutputConstants.MONO_CHANNELS)
                last_exc: Exception | None = None
                for channel in candidates:
                    try:
                        stream = sd.OutputStream(
                            device=device_index,
                            samplerate=sample_rate,
                            blocksize=block_size,
                            channels=channel,
                            dtype=AudioEngineConstants.FLOAT32_DTYPE,
                            latency=MasterOutputConstants.LATENCY_HINT,
                            extra_settings=extra,
                            callback=callback,
                        )
                        return ServiceResult.s_Ok(
                            SoundDeviceManagedStream(stream), MasterOutputConstants.MSG_OPENED
                        )
                    except Exception as exc:
                        last_exc = exc
                return ServiceResult.s_Err(
                    f"Failed to open hardware output stream: {last_exc}", code=StatusCode.ERROR
                )
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed opening output stream: {exc}", code=StatusCode.ERROR
            )
        finally:
            pass
