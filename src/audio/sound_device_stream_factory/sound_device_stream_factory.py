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
from src.audio.port_audio_library import PortAudioLibrary
from src.audio.sound_device_managed_stream import SoundDeviceManagedStream
from src.diagnostics import FirstErrorLog, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode, TimeUnitConstants
from src.dsp_math import DspUnitConverter
from src.win32 import WindowsComApartmentScope


class SoundDeviceStreamFactory(IAudioStreamFactory):
    """Concrete sounddevice stream factory producing float32 PortAudio input and output streams."""

    def __init__(self, sounddevice_module: Any | None = None) -> None:
        """Bind optional sounddevice module override for hardware-free unit tests."""
        try:
            self.__m_library: PortAudioLibrary = PortAudioLibrary(sounddevice_module)
            # A lost device is tried again every few seconds: each kind of error is logged once.
            self.__m_failures: FirstErrorLog = FirstErrorLog(RuntimeEventCategory.DEVICE)
        except Exception as exc:
            raise RuntimeError(f"Failed initializing SoundDeviceStreamFactory: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_DescribeInput(sd_mod: Any, device_index: int | None) -> dict[str, Any]:
        """Return PortAudio's record of the microphone, or of the default one; empty if unknown."""
        try:
            target_idx = device_index
            if target_idx is None:
                default_pair = sd_mod.default.device
                if default_pair and default_pair[0] is not None and int(default_pair[0]) >= 0:
                    target_idx = int(default_pair[0])
            return {} if target_idx is None else dict(sd_mod.query_devices(target_idx))
        except Exception:
            return {}
        finally:
            pass

    @staticmethod
    def c_IsWasapi(sd_mod: Any, device: dict[str, Any]) -> bool:
        """Return True when the device of this record is driven by WASAPI."""
        try:
            host = sd_mod.query_hostapis(int(device.get(DeviceJsonKeys.HOST_API_RAW, 0)))
            host_name = str(host.get(DeviceJsonKeys.NAME, ""))
            return HostApiType.s_FromName(host_name) == HostApiType.WASAPI
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_PickCaptureLatencyMs(sd_mod: Any, device: dict[str, Any]) -> tuple[float, float]:
        """Return the latency to ask for and PortAudio's own one; 0.0 twice: ask for none.

        PortAudio empties a WASAPI microphone every few ms, so a longer buffer delays nothing: it is
        room for callbacks that come late (KD-072). Other systems fill the buffer first.
        """
        try:
            if not SoundDeviceStreamFactory.c_IsWasapi(sd_mod, device):
                return 0.0, 0.0
            usual_s = float(device.get(DeviceJsonKeys.DEFAULT_HIGH_INPUT_LATENCY, 0.0))
            usual_ms = usual_s * TimeUnitConstants.MS_PER_SEC
            return max(AudioEngineConstants.CAPTURE_RESERVE_MS, usual_ms), usual_ms
        except Exception:
            return 0.0, 0.0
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
            with PortAudioLibrary.LOCK, WindowsComApartmentScope():
                sd = self.__m_library.m_load()
                device = SoundDeviceStreamFactory.c_DescribeInput(sd, device_index)
                mono = AudioEngineConstants.CHANNEL_COUNT
                max_channels = int(device.get(DeviceJsonKeys.MAX_INPUT_CHANNELS, mono))
                latency_ms, usual_ms = SoundDeviceStreamFactory.c_PickCaptureLatencyMs(sd, device)
                channel_counts = [mono]
                if max_channels >= AudioEngineConstants.FALLBACK_STEREO_CHANNELS:
                    channel_counts.append(AudioEngineConstants.FALLBACK_STEREO_CHANNELS)
                block_sizes = (block_size, AudioEngineConstants.FALLBACK_AUTO_BLOCKSIZE)
                candidates: list[tuple[int, int]] = [
                    (channel_count, host_block_size)
                    for host_block_size in block_sizes
                    for channel_count in channel_counts
                ]

                last_exc: Exception | None = None
                for channels, blk in candidates:
                    try:
                        stream = sd.InputStream(
                            device=device_index,
                            samplerate=sample_rate,
                            blocksize=blk,
                            channels=channels,
                            dtype=AudioEngineConstants.FLOAT32_DTYPE,
                            latency=latency_ms / TimeUnitConstants.MS_PER_SEC or None,
                            callback=callback,
                        )
                        actual_sr = int(stream.samplerate)
                        if actual_sr != sample_rate:
                            stream.close()
                            return ServiceResult.s_Err(
                                AudioEngineConstants.MSG_RATE_MISMATCH.format(
                                    requested=sample_rate,
                                    negotiated=actual_sr,
                                    device_index=device_index,
                                ),
                                code=StatusCode.ERROR,
                            )
                        self.__m_failures.m_forget()
                        # PortAudio reports its whole buffer: a block and the longer of both
                        block_ms = DspUnitConverter.s_SamplesToMs(blk, sample_rate)
                        reserve_ms = (
                            max(latency_ms, block_ms) - max(usual_ms, block_ms)
                            if latency_ms > 0.0
                            else None
                        )
                        return ServiceResult.s_Ok(
                            SoundDeviceManagedStream(stream, reserve_ms),
                            AudioEngineConstants.MSG_INPUT_OPENED,
                        )
                    except Exception as exc:
                        last_exc = exc

                raise RuntimeError("No format opened the microphone") from last_exc
        except Exception as exc:
            self.__m_failures.m_report(AudioEngineConstants.MSG_INPUT_OPEN_FAILED, exc)
            return ServiceResult.s_Err(AudioEngineConstants.MSG_INPUT_OPEN_FAILED)
        finally:
            pass

    @staticmethod
    def c_BuildOutputExtraSettings(sd_mod: Any, device_index: int) -> Any:
        """Return WasapiSettings(auto_convert=True) for WASAPI devices so shared mode resamples."""
        try:
            device = sd_mod.query_devices(device_index)
            if not SoundDeviceStreamFactory.c_IsWasapi(sd_mod, device):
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
            with PortAudioLibrary.LOCK, WindowsComApartmentScope():
                sd = self.__m_library.m_load()
                extra = SoundDeviceStreamFactory.c_BuildOutputExtraSettings(sd, device_index)
                latency = (
                    MasterOutputConstants.LATENCY_HINT
                    if extra is None  # not WASAPI
                    else MasterOutputConstants.WASAPI_LATENCY_S
                )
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
                            latency=latency,
                            extra_settings=extra,
                            callback=callback,
                        )
                        self.__m_failures.m_forget()
                        return ServiceResult.s_Ok(
                            SoundDeviceManagedStream(stream), MasterOutputConstants.MSG_OPENED
                        )
                    except Exception as exc:
                        last_exc = exc
                raise RuntimeError("No channel count opened the output") from last_exc
        except Exception as exc:
            self.__m_failures.m_report(MasterOutputConstants.MSG_OPEN_FAILED, exc)
            return ServiceResult.s_Err(MasterOutputConstants.MSG_OPEN_FAILED)
        finally:
            pass
