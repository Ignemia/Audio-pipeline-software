"""Microservice discovering, filtering, probing, and caching hardware audio endpoints."""

from src.audio.audio_device_info import AudioDeviceInfo
from src.audio.device_constants import DeviceConstants
from src.audio.device_discovery_service.utils import (
    Audio_Classify_Direction,
    Audio_Select_Preferred_Host_Api_Index,
)
from src.audio.device_json_keys import DeviceJsonKeys
from src.audio.enums import AudioDeviceDirection, HostApiType
from src.audio.i_audio_backend_provider import IAudioBackendProvider
from src.audio.sound_device_backend_provider import SoundDeviceBackendProvider
from src.audio.virtual_cable_detector import VirtualCableDetector
from src.common import JsonNumber
from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode


class DeviceDiscoveryService:
    """Microservice discovering, filtering, probing, and caching hardware audio endpoints."""

    def __init__(self, backend: IAudioBackendProvider | None = None) -> None:
        """Initialize discovery service with its backend provider."""
        try:
            self.__m_backend: IAudioBackendProvider = (
                backend if backend is not None else SoundDeviceBackendProvider()
            )
            self.__m_cached_devices: list[AudioDeviceInfo] = []
            self.__m_active_host_api_name: str = HostApiType.WASAPI.value
            self.__m_default_input_index: int = DeviceConstants.INVALID_DEVICE_INDEX
            self.__m_default_output_index: int = DeviceConstants.INVALID_DEVICE_INDEX
            self.__m_virtual_detector: VirtualCableDetector = VirtualCableDetector()
        except Exception as exc:
            raise RuntimeError(f"Failed initializing DeviceDiscoveryService: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_ParseLatencySeconds(raw: dict[str, object], key: str) -> float:
        """Extract a finite non-negative latency in seconds from a raw backend device dict."""
        try:
            return max(0.0, JsonNumber.s_Float(raw.get(key)) or 0.0)
        except Exception:
            return 0.0
        finally:
            pass

    def __m_probe_supported_rates(
        self,
        device_index: int,
        direction: AudioDeviceDirection,
        fallback_rate: int,
    ) -> tuple[int, ...]:
        """Probe standard sample rates non-destructively and return supported tuple."""
        try:
            is_input = direction != AudioDeviceDirection.OUTPUT
            supported: list[int] = []
            for rate in DeviceConstants.PROBE_RATES_HZ:
                if self.__m_backend.m_check_settings(
                    device_index=device_index,
                    channels=DeviceConstants.PROBE_CHANNELS,
                    sample_rate=rate,
                    is_input=is_input,
                ):
                    supported.append(rate)
            if not supported and fallback_rate > 0:
                supported.append(fallback_rate)
            return tuple(supported)
        except Exception:
            return (fallback_rate,) if fallback_rate > 0 else ()
        finally:
            pass

    def m_restart_backend_and_scan(self) -> ServiceResult[list[AudioDeviceInfo]]:
        """Restart PortAudio, which kills every open stream, then scan the devices.

        The cached list stays as it is when the backend cannot be restarted.
        """
        try:
            if not self.__m_backend.m_refresh_backend():
                return ServiceResult.s_Err(DeviceConstants.MSG_REFRESH_FAILED)
            return self.m_scan_devices()
        except Exception as exc:
            return ServiceResult.s_Err(f"Device refresh failed: {exc}")
        finally:
            pass

    def m_scan_devices(self) -> ServiceResult[list[AudioDeviceInfo]]:
        """Query backend, filter to preferred host API, probe sample rates, and cache.

        The cached list stays as it is when the backend does not answer.
        """
        try:
            host_apis = self.__m_backend.m_query_host_apis()
            if not host_apis:
                return ServiceResult.s_Err(DeviceConstants.MSG_NO_BACKEND)
            raw_devices = self.__m_backend.m_query_devices()
            def_in, def_out = self.__m_backend.m_get_default_indices()

            target_api_idx, api_label = Audio_Select_Preferred_Host_Api_Index(
                host_apis, HostApiType.WASAPI
            )
            self.__m_active_host_api_name = api_label
            if target_api_idx is not None and 0 <= target_api_idx < len(host_apis):
                host_info = host_apis[target_api_idx]
                raw_host_in = JsonNumber.s_Int(
                    host_info.get(DeviceJsonKeys.HOST_DEFAULT_INPUT_DEVICE)
                )
                raw_host_out = JsonNumber.s_Int(
                    host_info.get(DeviceJsonKeys.HOST_DEFAULT_OUTPUT_DEVICE)
                )
                if raw_host_in is not None and raw_host_in >= 0:
                    def_in = raw_host_in
                if raw_host_out is not None and raw_host_out >= 0:
                    def_out = raw_host_out

            self.__m_default_input_index = def_in
            self.__m_default_output_index = def_out

            discovered: list[AudioDeviceInfo] = []
            for idx, raw in enumerate(raw_devices):
                raw_api_idx = int(str(raw.get(DeviceJsonKeys.HOST_API_RAW, -1)))
                if target_api_idx is not None and raw_api_idx != target_api_idx:
                    continue

                max_in = int(str(raw.get(DeviceJsonKeys.MAX_INPUT_CHANNELS, 0)))
                max_out = int(str(raw.get(DeviceJsonKeys.MAX_OUTPUT_CHANNELS, 0)))
                if max_in <= 0 and max_out <= 0:
                    continue

                api_name = (
                    str(host_apis[raw_api_idx].get(DeviceJsonKeys.NAME, HostApiType.OTHER.value))
                    if 0 <= raw_api_idx < len(host_apis)
                    else HostApiType.OTHER.value
                )
                host_enum = HostApiType.s_FromName(api_name)
                direction = Audio_Classify_Direction(max_in, max_out)
                default_sr = int(
                    float(
                        str(
                            raw.get(
                                DeviceJsonKeys.DEFAULT_SAMPLERATE,
                                DspBaseConstants.DEFAULT_SAMPLE_RATE,
                            )
                        )
                    )
                )
                rates = self.__m_probe_supported_rates(idx, direction, default_sr)
                is_def = (max_in > 0 and idx == def_in) or (max_out > 0 and idx == def_out)

                low_lat = DeviceDiscoveryService.c_ParseLatencySeconds(
                    raw, DeviceJsonKeys.DEFAULT_LOW_INPUT_LATENCY
                )
                high_lat = DeviceDiscoveryService.c_ParseLatencySeconds(
                    raw, DeviceJsonKeys.DEFAULT_HIGH_INPUT_LATENCY
                )

                discovered.append(
                    AudioDeviceInfo(
                        index=idx,
                        name=str(raw.get(DeviceJsonKeys.NAME, f"Device {idx}")),
                        host_api=host_enum,
                        direction=direction,
                        max_in_channels=max_in,
                        max_out_channels=max_out,
                        supported_rates=rates,
                        is_default=is_def,
                        default_low_input_latency_s=low_lat,
                        default_high_input_latency_s=high_lat,
                    )
                )

            in_devs = [device for device in discovered if device.m_is_input_capable()]
            has_def_in = any(
                device.m_get_index() == self.__m_default_input_index for device in in_devs
            )
            if in_devs and not has_def_in:
                physical_in = [
                    device
                    for device in in_devs
                    if not self.__m_virtual_detector.m_is_virtual_microphone(device.m_get_name())
                ]
                self.__m_default_input_index = (
                    physical_in[0].m_get_index() if physical_in else in_devs[0].m_get_index()
                )

            self.__m_cached_devices = discovered
            return ServiceResult.s_Ok(list(discovered), DeviceConstants.MSG_SCAN_OK)
        except Exception as exc:
            return ServiceResult.s_Err(f"Audio device scan failed: {exc}")
        finally:
            pass

    def m_ensure_scanned(self) -> bool:
        """Scan the devices when none are cached; True when a list is cached afterwards."""
        try:
            if not self.__m_cached_devices:
                self.m_scan_devices()
            return bool(self.__m_cached_devices)
        except Exception:
            return False
        finally:
            pass

    def m_get_cached_devices(self) -> list[AudioDeviceInfo]:
        """Return shallow copy of all cached hardware endpoints."""
        try:
            return list(self.__m_cached_devices)
        except Exception:
            return []
        finally:
            pass

    def m_get_input_devices(self) -> list[AudioDeviceInfo]:
        """Return all input-capable endpoints."""
        try:
            return [device for device in self.__m_cached_devices if device.m_is_input_capable()]
        except Exception:
            return []
        finally:
            pass

    def m_get_output_devices(self) -> list[AudioDeviceInfo]:
        """Return all output-capable endpoints."""
        try:
            return [device for device in self.__m_cached_devices if device.m_is_output_capable()]
        except Exception:
            return []
        finally:
            pass

    def m_find_device_by_index(self, device_index: int) -> ServiceResult[AudioDeviceInfo]:
        """Look up a cached device by its backend index."""
        try:
            for dev in self.__m_cached_devices:
                if dev.m_get_index() == device_index:
                    return ServiceResult.s_Ok(dev)
            return ServiceResult.s_Err(
                f"{DeviceConstants.MSG_NOT_FOUND}: index {device_index}",
                code=StatusCode.INVALID_PARAMETER,
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Device lookup error: {exc}")
        finally:
            pass

    def m_find_device_by_name(
        self,
        name: str,
        direction: AudioDeviceDirection = AudioDeviceDirection.INPUT,
    ) -> ServiceResult[AudioDeviceInfo]:
        """Find first matching device by exact or substring name for direction."""
        try:
            candidates = (
                self.m_get_input_devices()
                if direction == AudioDeviceDirection.INPUT
                else self.m_get_output_devices()
            )
            target = name.strip().lower()
            for dev in candidates:
                if dev.m_get_name().lower() == target:
                    return ServiceResult.s_Ok(dev)
            for dev in candidates:
                if target and target in dev.m_get_name().lower():
                    return ServiceResult.s_Ok(dev)
            return ServiceResult.s_Err(
                f"{DeviceConstants.MSG_NOT_FOUND}: '{name}'",
                code=StatusCode.INVALID_PARAMETER,
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Device lookup error: {exc}")
        finally:
            pass

    def m_get_default_input(self) -> ServiceResult[AudioDeviceInfo]:
        """Return default physical (non-virtual) input microphone descriptor if available."""
        try:
            in_devs = self.m_get_input_devices()
            if not in_devs:
                return ServiceResult.s_Err(
                    DeviceConstants.MSG_NO_DEFAULT_INPUT, code=StatusCode.WARNING
                )
            physical = [
                device
                for device in in_devs
                if not self.__m_virtual_detector.m_is_virtual_microphone(device.m_get_name())
            ]
            candidates = physical if physical else in_devs
            for dev in candidates:
                if dev.m_get_index() == self.__m_default_input_index or dev.m_is_default():
                    return ServiceResult.s_Ok(dev)
            return ServiceResult.s_Ok(candidates[0])
        except Exception as exc:
            return ServiceResult.s_Err(f"Default input lookup error: {exc}")
        finally:
            pass

    def m_build_api_payload(self) -> dict[str, object]:
        """Serialize input/output hardware endpoints for GET /api/devices."""
        try:
            return {
                DeviceJsonKeys.HOST_API: self.__m_active_host_api_name,
                DeviceJsonKeys.DEFAULT_INPUT_INDEX: self.__m_default_input_index,
                DeviceJsonKeys.DEFAULT_OUTPUT_INDEX: self.__m_default_output_index,
                DeviceJsonKeys.INPUTS: [
                    device.m_to_dict() for device in self.m_get_input_devices()
                ],
                DeviceJsonKeys.OUTPUTS: [
                    device.m_to_dict() for device in self.m_get_output_devices()
                ],
            }
        except Exception as exc:
            raise RuntimeError(f"Device list unavailable: {exc}") from exc
        finally:
            pass
