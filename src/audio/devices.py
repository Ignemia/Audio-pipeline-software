"""Hardware audio device enumeration, rate probing, and host-API discovery."""

from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, ClassVar

from src.audio.com_guard import WindowsComApartmentScope
from src.dsp_core import ServiceResult, StatusCode


class AudioDeviceDirection(Enum):
    """Supported signal flow direction of a hardware audio endpoint."""

    INPUT = "input"
    OUTPUT = "output"
    DUPLEX = "duplex"


class HostApiType(Enum):
    """Normalized operating-system audio host API identifiers."""

    WASAPI = "Windows WASAPI"
    WDM_KS = "Windows WDM-KS"
    DIRECTSOUND = "Windows DirectSound"
    MME = "MME"
    OTHER = "Other"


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
    MSG_NOT_FOUND: str = "Audio device not found"
    MSG_NO_DEFAULT_INPUT: str = "No default input device available"


class DeviceJsonKeys:
    """Canonical dictionary keys for hardware device discovery payloads."""

    INDEX: str = "index"
    NAME: str = "name"
    HOST_API: str = "host_api"
    HOST_API_RAW: str = "hostapi"
    DIRECTION: str = "direction"
    MAX_INPUT_CHANNELS: str = "max_input_channels"
    MAX_OUTPUT_CHANNELS: str = "max_output_channels"
    DEFAULT_SAMPLERATE: str = "default_samplerate"
    SUPPORTED_RATES: str = "rates"
    IS_DEFAULT: str = "is_default"
    INPUTS: str = "inputs"
    OUTPUTS: str = "outputs"
    DEFAULT_INPUT_INDEX: str = "default_input_index"
    DEFAULT_OUTPUT_INDEX: str = "default_output_index"
    HOST_DEFAULT_INPUT_DEVICE: str = "default_input_device"
    HOST_DEFAULT_OUTPUT_DEVICE: str = "default_output_device"


class AudioDeviceInfo:
    """Immutable descriptor representing a single hardware audio endpoint."""

    def __init__(
        self,
        index: int,
        name: str,
        host_api: HostApiType,
        direction: AudioDeviceDirection,
        max_in_channels: int,
        max_out_channels: int,
        supported_rates: tuple[int, ...],
        is_default: bool = False,
    ) -> None:
        self._index: int = index
        self.m_name: str = name
        self._host_api: HostApiType = host_api
        self._direction: AudioDeviceDirection = direction
        self._max_in_channels: int = max_in_channels
        self._max_out_channels: int = max_out_channels
        self._supported_rates: tuple[int, ...] = supported_rates
        self._is_default: bool = is_default

    def get_index(self) -> int:
        """Return backend device index."""
        return self._index

    def get_name(self) -> str:
        """Return human-readable endpoint name."""
        return self.m_name

    def get_host_api(self) -> HostApiType:
        """Return normalized host API enum."""
        return self._host_api

    def get_direction(self) -> AudioDeviceDirection:
        """Return INPUT, OUTPUT, or DUPLEX direction."""
        return self._direction

    def get_max_input_channels(self) -> int:
        """Return maximum supported input channel count."""
        return self._max_in_channels

    def get_max_output_channels(self) -> int:
        """Return maximum supported output channel count."""
        return self._max_out_channels

    def get_supported_rates(self) -> tuple[int, ...]:
        """Return probed supported sample rates in Hz."""
        return self._supported_rates

    def is_default(self) -> bool:
        """Return True if this device is the OS default for its direction."""
        return self._is_default

    def supports_rate(self, sample_rate_hz: int) -> bool:
        """Return True if sample_rate_hz is supported by this device."""
        return sample_rate_hz in self._supported_rates

    def is_input_capable(self) -> bool:
        """Return True if this device exposes at least one input channel."""
        return self._max_in_channels > 0

    def is_output_capable(self) -> bool:
        """Return True if this device exposes at least one output channel."""
        return self._max_out_channels > 0

    def to_dict(self) -> dict[str, object]:
        """Serialize device metadata to a JSON-safe dictionary."""
        return {
            DeviceJsonKeys.INDEX: self._index,
            DeviceJsonKeys.NAME: self.m_name,
            DeviceJsonKeys.HOST_API: self._host_api.value,
            DeviceJsonKeys.DIRECTION: self._direction.value,
            DeviceJsonKeys.MAX_INPUT_CHANNELS: self._max_in_channels,
            DeviceJsonKeys.MAX_OUTPUT_CHANNELS: self._max_out_channels,
            DeviceJsonKeys.SUPPORTED_RATES: list(self._supported_rates),
            DeviceJsonKeys.IS_DEFAULT: self._is_default,
        }


class IAudioBackendProvider(ABC):
    """Abstract PortAudio/WASAPI query provider for Dependency Inversion and hardware-free tests."""

    @abstractmethod
    def query_host_apis(self) -> list[dict[str, object]]:
        """Return raw host API descriptors."""
        ...

    @abstractmethod
    def query_devices(self) -> list[dict[str, object]]:
        """Return raw device descriptors."""
        ...

    @abstractmethod
    def get_default_indices(self) -> tuple[int, int]:
        """Return (default_input_index, default_output_index)."""
        ...

    @abstractmethod
    def check_settings(
        self,
        device_index: int,
        channels: int,
        sample_rate: int,
        is_input: bool,
    ) -> bool:
        """Return True if the device accepts the requested channel/rate settings."""
        ...

    @abstractmethod
    def refresh_backend(self) -> bool:
        """Re-initialize audio backend to detect hot-plugged devices."""
        ...


class SoundDeviceBackendProvider(IAudioBackendProvider):
    """Concrete PortAudio / WASAPI adapter backed by the sounddevice package."""

    def _import_sounddevice(self) -> Any | None:
        """Lazily import sounddevice so environments without PortAudio degrade cleanly."""
        try:
            import sounddevice as sd

            return sd
        except Exception:
            return None

    def query_host_apis(self) -> list[dict[str, object]]:
        """Return PortAudio host API records."""
        sd = self._import_sounddevice()
        if sd is None:
            return []
        with WindowsComApartmentScope():
            raw_apis = sd.query_hostapis()  # type: ignore[attr-defined]
            return [dict(item) for item in raw_apis]

    def query_devices(self) -> list[dict[str, object]]:
        """Return PortAudio device records."""
        sd = self._import_sounddevice()
        if sd is None:
            return []
        with WindowsComApartmentScope():
            raw_devs = sd.query_devices()  # type: ignore[attr-defined]
            return [dict(item) for item in raw_devs]

    def get_default_indices(self) -> tuple[int, int]:
        """Return PortAudio default (input, output) device indices."""
        sd = self._import_sounddevice()
        if sd is None:
            return (DeviceConstants.INVALID_DEVICE_INDEX, DeviceConstants.INVALID_DEVICE_INDEX)
        with WindowsComApartmentScope():
            pair = sd.default.device  # type: ignore[attr-defined]
            in_idx = int(pair[0]) if pair[0] is not None else DeviceConstants.INVALID_DEVICE_INDEX
            out_idx = int(pair[1]) if pair[1] is not None else DeviceConstants.INVALID_DEVICE_INDEX
            return (in_idx, out_idx)

    def check_settings(
        self,
        device_index: int,
        channels: int,
        sample_rate: int,
        is_input: bool,
    ) -> bool:
        """Probe whether PortAudio accepts the specified device, channel count, and rate."""
        sd = self._import_sounddevice()
        if sd is None:
            return False
        with WindowsComApartmentScope():
            try:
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

    def refresh_backend(self) -> bool:
        """Terminate and re-initialize PortAudio to pick up newly attached hardware."""
        sd = self._import_sounddevice()
        if sd is None:
            return False
        with WindowsComApartmentScope():
            try:
                sd._terminate()  # type: ignore[attr-defined]
                sd._initialize()  # type: ignore[attr-defined]
                return True
            except Exception:
                return False


class DeviceDiscoveryService:
    """Microservice discovering, filtering, probing, and caching hardware audio endpoints."""

    def __init__(
        self,
        backend: IAudioBackendProvider | None = None,
        preferred_api: HostApiType = HostApiType.WASAPI,
    ) -> None:
        self._backend: IAudioBackendProvider = (
            backend if backend is not None else SoundDeviceBackendProvider()
        )
        self._preferred_api: HostApiType = preferred_api
        self._cached_devices: list[AudioDeviceInfo] = []
        self._active_host_api_name: str = preferred_api.value
        self._default_input_index: int = DeviceConstants.INVALID_DEVICE_INDEX
        self._default_output_index: int = DeviceConstants.INVALID_DEVICE_INDEX

    def _normalize_host_api(self, raw_name: str) -> HostApiType:
        """Map raw PortAudio host API string to HostApiType enum."""
        for member in HostApiType:
            if member.value.lower() == raw_name.lower():
                return member
        return HostApiType.OTHER

    def _select_preferred_host_api_index(
        self,
        host_apis: list[dict[str, object]],
    ) -> tuple[int | None, str]:
        """Return preferred host API index if present, else fall back to first available."""
        for idx, api in enumerate(host_apis):
            name = str(api.get(DeviceJsonKeys.NAME, ""))
            if name.lower() == self._preferred_api.value.lower():
                return (idx, name)
        if host_apis:
            return (None, str(host_apis[0].get(DeviceJsonKeys.NAME, HostApiType.OTHER.value)))
        return (None, HostApiType.OTHER.value)

    def _classify_direction(self, max_in: int, max_out: int) -> AudioDeviceDirection:
        """Classify endpoint direction based on input/output channel capacities."""
        if max_in > 0 and max_out > 0:
            return AudioDeviceDirection.DUPLEX
        if max_in > 0:
            return AudioDeviceDirection.INPUT
        return AudioDeviceDirection.OUTPUT

    def _probe_supported_rates(
        self,
        device_index: int,
        direction: AudioDeviceDirection,
        fallback_rate: int,
    ) -> tuple[int, ...]:
        """Probe standard sample rates non-destructively and return supported tuple."""
        is_input = direction != AudioDeviceDirection.OUTPUT
        supported: list[int] = []
        for rate in DeviceConstants.PROBE_RATES_HZ:
            if self._backend.check_settings(
                device_index=device_index,
                channels=DeviceConstants.PROBE_CHANNELS,
                sample_rate=rate,
                is_input=is_input,
            ):
                supported.append(rate)
        if not supported and fallback_rate > 0:
            supported.append(fallback_rate)
        return tuple(supported)

    def scan_devices(self, force_refresh: bool = False) -> ServiceResult[list[AudioDeviceInfo]]:
        """Query backend, filter to preferred host API, probe sample rates, and cache devices."""
        if force_refresh:
            self._backend.refresh_backend()

        host_apis = self._backend.query_host_apis()
        raw_devices = self._backend.query_devices()
        def_in, def_out = self._backend.get_default_indices()

        target_api_idx, api_label = self._select_preferred_host_api_index(host_apis)
        self._active_host_api_name = api_label
        if target_api_idx is not None and 0 <= target_api_idx < len(host_apis):
            host_info = host_apis[target_api_idx]
            raw_host_in = host_info.get(DeviceJsonKeys.HOST_DEFAULT_INPUT_DEVICE)
            raw_host_out = host_info.get(DeviceJsonKeys.HOST_DEFAULT_OUTPUT_DEVICE)
            if (
                isinstance(raw_host_in, int)
                and not isinstance(raw_host_in, bool)
                and raw_host_in >= 0
            ):
                def_in = raw_host_in
            if (
                isinstance(raw_host_out, int)
                and not isinstance(raw_host_out, bool)
                and raw_host_out >= 0
            ):
                def_out = raw_host_out

        self._default_input_index = def_in
        self._default_output_index = def_out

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
            host_enum = self._normalize_host_api(api_name)
            direction = self._classify_direction(max_in, max_out)
            default_sr = int(
                float(
                    str(
                        raw.get(
                            DeviceJsonKeys.DEFAULT_SAMPLERATE,
                            DeviceConstants.DEFAULT_SAMPLE_RATE_FALLBACK,
                        )
                    )
                )
            )
            rates = self._probe_supported_rates(idx, direction, default_sr)
            is_def = (max_in > 0 and idx == def_in) or (max_out > 0 and idx == def_out)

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
                )
            )

        # Ensure default input index falls back to first WASAPI input when OS default is on another
        # API
        in_devs = [d for d in discovered if d.is_input_capable()]
        if in_devs and not any(d.get_index() == self._default_input_index for d in in_devs):
            self._default_input_index = in_devs[0].get_index()

        self._cached_devices = discovered
        return ServiceResult.s_Ok(list(discovered), DeviceConstants.MSG_SCAN_OK)

    def get_cached_devices(self) -> list[AudioDeviceInfo]:
        """Return shallow copy of all cached hardware endpoints."""
        return list(self._cached_devices)

    def get_input_devices(self) -> list[AudioDeviceInfo]:
        """Return all input-capable endpoints."""
        return [d for d in self._cached_devices if d.is_input_capable()]

    def get_output_devices(self) -> list[AudioDeviceInfo]:
        """Return all output-capable endpoints."""
        return [d for d in self._cached_devices if d.is_output_capable()]

    def find_device_by_index(self, device_index: int) -> ServiceResult[AudioDeviceInfo]:
        """Look up a cached device by its backend index."""
        for dev in self._cached_devices:
            if dev.get_index() == device_index:
                return ServiceResult.s_Ok(dev)
        return ServiceResult.s_Err(
            f"{DeviceConstants.MSG_NOT_FOUND}: index {device_index}",
            code=StatusCode.INVALID_PARAMETER,
        )

    def find_device_by_name(
        self,
        name: str,
        direction: AudioDeviceDirection = AudioDeviceDirection.INPUT,
    ) -> ServiceResult[AudioDeviceInfo]:
        """Find first matching device by exact or substring name for the given direction."""
        candidates = (
            self.get_input_devices()
            if direction == AudioDeviceDirection.INPUT
            else self.get_output_devices()
        )
        target = name.strip().lower()
        for dev in candidates:
            if dev.get_name().lower() == target:
                return ServiceResult.s_Ok(dev)
        for dev in candidates:
            if target and target in dev.get_name().lower():
                return ServiceResult.s_Ok(dev)
        return ServiceResult.s_Err(
            f"{DeviceConstants.MSG_NOT_FOUND}: '{name}'",
            code=StatusCode.INVALID_PARAMETER,
        )

    def get_default_input(self) -> ServiceResult[AudioDeviceInfo]:
        """Return default input microphone descriptor if available."""
        in_devs = self.get_input_devices()
        for dev in in_devs:
            if dev.get_index() == self._default_input_index or dev.is_default():
                return ServiceResult.s_Ok(dev)
        if in_devs:
            return ServiceResult.s_Ok(in_devs[0])
        return ServiceResult.s_Err(DeviceConstants.MSG_NO_DEFAULT_INPUT, code=StatusCode.WARNING)

    def build_api_payload(self) -> dict[str, object]:
        """Serialize input/output hardware endpoints for GET /api/devices."""
        return {
            DeviceJsonKeys.HOST_API: self._active_host_api_name,
            DeviceJsonKeys.DEFAULT_INPUT_INDEX: self._default_input_index,
            DeviceJsonKeys.DEFAULT_OUTPUT_INDEX: self._default_output_index,
            DeviceJsonKeys.INPUTS: [d.to_dict() for d in self.get_input_devices()],
            DeviceJsonKeys.OUTPUTS: [d.to_dict() for d in self.get_output_devices()],
        }


__all__ = [
    "AudioDeviceDirection",
    "HostApiType",
    "DeviceConstants",
    "DeviceJsonKeys",
    "AudioDeviceInfo",
    "IAudioBackendProvider",
    "SoundDeviceBackendProvider",
    "DeviceDiscoveryService",
]
