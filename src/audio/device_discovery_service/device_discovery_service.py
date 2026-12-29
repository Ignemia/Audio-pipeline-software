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
from src.diagnostics import RuntimeEventCategory, RuntimeLog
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
        No device at all is a result; devices that cannot be read are not.
        """
        try:
            host_apis = self.__m_backend.m_query_host_apis()
            if not host_apis:
                return ServiceResult.s_Err(DeviceConstants.MSG_NO_BACKEND)
            queried = self.__m_backend.m_query_devices()
            raw_devices = queried.m_get_data()
            if queried.m_is_err() or raw_devices is None:
                return ServiceResult.s_Err(queried.m_get_message())
            api_index, api_label = Audio_Select_Preferred_Host_Api_Index(
                host_apis, HostApiType.WASAPI
            )
            self.__m_active_host_api_name = api_label
            self.__m_default_input_index, self.__m_default_output_index = self.__m_resolve_defaults(
                host_apis[api_index] if api_index is not None else {}
            )
            built = (
                self.__m_build_device(index, raw, host_apis, api_index)
                for index, raw in enumerate(raw_devices)
            )
            self.__m_cached_devices = [device for device in built if device is not None]
            microphones = self.m_get_input_devices()
            listed = [device.m_index for device in microphones]
            if microphones and self.__m_default_input_index not in listed:
                self.__m_default_input_index = self.__m_pick_microphone(microphones).m_index
            return ServiceResult.s_Ok(list(self.__m_cached_devices), DeviceConstants.MSG_SCAN_OK)
        except Exception as exc:
            RuntimeLog.s_Error(
                DeviceConstants.MSG_SCAN_FAILED, RuntimeEventCategory.DEVICE, exc=exc
            )
            return ServiceResult.s_Err(f"Audio device scan failed: {exc}")
        finally:
            pass

    def __m_resolve_defaults(self, host_api: dict[str, object]) -> tuple[int, int]:
        """Return the default input and output: of this sound system where it has one."""
        try:
            system_input, system_output = self.__m_backend.m_get_default_indices()
            own_input = JsonNumber.s_Int(host_api.get(DeviceJsonKeys.HOST_DEFAULT_INPUT_DEVICE))
            own_output = JsonNumber.s_Int(host_api.get(DeviceJsonKeys.HOST_DEFAULT_OUTPUT_DEVICE))
            return (
                own_input if own_input is not None and own_input >= 0 else system_input,
                own_output if own_output is not None and own_output >= 0 else system_output,
            )
        except Exception as exc:
            raise RuntimeError(f"Default devices unavailable: {exc}") from exc
        finally:
            pass

    def __m_build_device(
        self,
        index: int,
        raw: dict[str, object],
        host_apis: list[dict[str, object]],
        wanted_api: int | None,
    ) -> AudioDeviceInfo | None:
        """Turn PortAudio's dictionary into a device, or None when it is not listed.

        Not listed are other sound systems, devices without channels, and entries that cannot be
        read: one odd driver must not empty the list, so it is logged and left out.
        """
        try:
            api = int(str(raw.get(DeviceJsonKeys.HOST_API_RAW, -1)))
            inputs = int(str(raw.get(DeviceJsonKeys.MAX_INPUT_CHANNELS, 0)))
            outputs = int(str(raw.get(DeviceJsonKeys.MAX_OUTPUT_CHANNELS, 0)))
            if wanted_api not in (None, api) or (inputs <= 0 and outputs <= 0):
                return None
            host = host_apis[api] if 0 <= api < len(host_apis) else {}
            direction = Audio_Classify_Direction(inputs, outputs)
            own_rate = raw.get(
                DeviceJsonKeys.DEFAULT_SAMPLERATE, DspBaseConstants.DEFAULT_SAMPLE_RATE
            )
            return AudioDeviceInfo(
                m_index=index,
                m_name=str(raw.get(DeviceJsonKeys.NAME, f"Device {index}")),
                m_host_api=HostApiType.s_FromName(str(host.get(DeviceJsonKeys.NAME, ""))),
                m_direction=direction,
                m_max_input_channels=inputs,
                m_max_output_channels=outputs,
                m_supported_rates=self.__m_probe_supported_rates(
                    index, direction, int(float(str(own_rate)))
                ),
                m_is_default=(inputs > 0 and index == self.__m_default_input_index)
                or (outputs > 0 and index == self.__m_default_output_index),
                m_default_low_input_latency_s=self.c_ParseLatencySeconds(
                    raw, DeviceJsonKeys.DEFAULT_LOW_INPUT_LATENCY
                ),
                m_default_high_input_latency_s=self.c_ParseLatencySeconds(
                    raw, DeviceJsonKeys.DEFAULT_HIGH_INPUT_LATENCY
                ),
            )
        except Exception as exc:
            RuntimeLog.s_Warning(
                DeviceConstants.MSG_ENTRY_SKIPPED,
                RuntimeEventCategory.DEVICE,
                index=index,
                reason=str(exc),
            )
            return None
        finally:
            pass

    def __m_pick_microphone(self, microphones: list[AudioDeviceInfo]) -> AudioDeviceInfo:
        """Return the default microphone, or the first; a virtual cable only without real ones."""
        try:
            real = [
                device
                for device in microphones
                if not self.__m_virtual_detector.m_is_virtual_microphone(device.m_name)
            ]
            candidates = real or microphones
            for device in candidates:
                if device.m_index == self.__m_default_input_index:
                    return device
            return candidates[0]
        except Exception as exc:
            raise RuntimeError(f"No microphone to pick: {exc}") from exc
        finally:
            pass

    def m_ensure_scanned(self) -> ServiceResult[list[AudioDeviceInfo]]:
        """Return the cached devices, after a scan when there are none.

        An empty list means that there is no device; devices that cannot be read are an error.
        The scan logs the cause, so the error says it in words for the user.
        """
        try:
            if self.__m_cached_devices:
                return ServiceResult.s_Ok(list(self.__m_cached_devices))
            scanned = self.m_scan_devices()
            if scanned.m_is_err():
                return ServiceResult.s_Err(DeviceConstants.MSG_NO_DEVICE_RECORDS)
            return scanned
        except Exception:
            return ServiceResult.s_Err(DeviceConstants.MSG_NO_DEVICE_RECORDS)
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
                if dev.m_index == device_index:
                    return ServiceResult.s_Ok(dev)
            return ServiceResult.s_Err(
                f"{DeviceConstants.MSG_NOT_FOUND}: index {device_index}",
                code=StatusCode.NOT_FOUND,
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Device lookup error: {exc}")
        finally:
            pass

    def m_find_device_by_name(
        self,
        name: str,
        direction: AudioDeviceDirection = AudioDeviceDirection.INPUT,
        host_api: str = "",
    ) -> ServiceResult[AudioDeviceInfo]:
        """Find the device by exact name, else by a part of it.

        Without WASAPI one device is listed once per sound system; the one of host_api, the saved
        system, goes first. A device that this system does not list is taken from another one.
        """
        try:
            candidates = (
                self.m_get_input_devices()
                if direction == AudioDeviceDirection.INPUT
                else self.m_get_output_devices()
            )
            target = name.strip().lower()
            wanted_api = host_api.strip().lower()
            candidates = sorted(  # stable: the order of the list stays within each group
                candidates, key=lambda dev: dev.m_host_api.value.lower() != wanted_api
            )
            for dev in candidates:
                if dev.m_name.lower() == target:
                    return ServiceResult.s_Ok(dev)
            for dev in candidates:
                if target and target in dev.m_name.lower():
                    return ServiceResult.s_Ok(dev)
            return ServiceResult.s_Err(
                f"{DeviceConstants.MSG_NOT_FOUND}: '{name}'",
                code=StatusCode.NOT_FOUND,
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
                    DeviceConstants.MSG_NO_DEFAULT_INPUT, code=StatusCode.NO_DATA
                )
            return ServiceResult.s_Ok(self.__m_pick_microphone(in_devs))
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
