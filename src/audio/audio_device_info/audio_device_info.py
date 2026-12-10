"""Immutable descriptor representing a single hardware audio endpoint."""

from src.audio.device_json_keys import DeviceJsonKeys
from src.audio.enums import AudioDeviceDirection, BufferSizePreset, HostApiType
from src.dsp_core import DspBaseConstants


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
        default_low_input_latency_s: float = 0.0,
        default_high_input_latency_s: float = 0.0,
    ) -> None:
        """Initialize endpoint descriptor fields."""
        try:
            self.__m_index: int = index
            self.m_name: str = name
            self.__m_host_api: HostApiType = host_api
            self.__m_direction: AudioDeviceDirection = direction
            self.__m_max_in_channels: int = max_in_channels
            self.__m_max_out_channels: int = max_out_channels
            self.__m_supported_rates: tuple[int, ...] = supported_rates
            self.__m_is_default: bool = is_default
            self.__m_default_low_input_latency_s: float = max(0.0, default_low_input_latency_s)
            self.__m_default_high_input_latency_s: float = max(0.0, default_high_input_latency_s)
        except Exception as exc:
            raise RuntimeError(f"Failed initializing AudioDeviceInfo: {exc}") from exc
        finally:
            pass

    def m_get_index(self) -> int:
        """Return backend device index."""
        try:
            return self.__m_index
        except Exception:
            return -1
        finally:
            pass

    def m_get_name(self) -> str:
        """Return human-readable endpoint name."""
        try:
            return self.m_name
        except Exception:
            return ""
        finally:
            pass

    def m_get_host_api(self) -> HostApiType:
        """Return normalized host API enum."""
        try:
            return self.__m_host_api
        except Exception:
            return HostApiType.OTHER
        finally:
            pass

    def m_get_direction(self) -> AudioDeviceDirection:
        """Return INPUT, OUTPUT, or DUPLEX direction."""
        try:
            return self.__m_direction
        except Exception:
            return AudioDeviceDirection.INPUT
        finally:
            pass

    def m_get_max_input_channels(self) -> int:
        """Return maximum supported input channel count."""
        try:
            return self.__m_max_in_channels
        except Exception:
            return 0
        finally:
            pass

    def m_get_max_output_channels(self) -> int:
        """Return maximum supported output channel count."""
        try:
            return self.__m_max_out_channels
        except Exception:
            return 0
        finally:
            pass

    def m_get_supported_rates(self) -> tuple[int, ...]:
        """Return probed supported sample rates in Hz."""
        try:
            return self.__m_supported_rates
        except Exception:
            return ()
        finally:
            pass

    def m_is_default(self) -> bool:
        """Return True if this device is the OS default for its direction."""
        try:
            return self.__m_is_default
        except Exception:
            return False
        finally:
            pass

    def m_supports_rate(self, sample_rate_hz: int) -> bool:
        """Return True if sample_rate_hz is supported by this device."""
        try:
            return sample_rate_hz in self.__m_supported_rates
        except Exception:
            return False
        finally:
            pass

    def m_is_input_capable(self) -> bool:
        """Return True if this device exposes at least one input channel."""
        try:
            return self.__m_max_in_channels > 0
        except Exception:
            return False
        finally:
            pass

    def m_is_output_capable(self) -> bool:
        """Return True if this device exposes at least one output channel."""
        try:
            return self.__m_max_out_channels > 0
        except Exception:
            return False
        finally:
            pass

    def m_get_default_input_latency_s(self) -> float:
        """Return preferred native input latency period in seconds (0.0 if unreported)."""
        try:
            if self.__m_default_high_input_latency_s > 0.0:
                return self.__m_default_high_input_latency_s
            return self.__m_default_low_input_latency_s
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_recommended_buffer_size(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
    ) -> BufferSizePreset | None:
        """Return smallest BufferSizePreset covering this input device's native period."""
        try:
            if not self.m_is_input_capable():
                return None
            return BufferSizePreset.s_ForLatency(
                self.m_get_default_input_latency_s(), sample_rate
            )
        except Exception:
            return None
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize device metadata to a JSON-safe dictionary."""
        try:
            payload: dict[str, object] = {
                DeviceJsonKeys.INDEX: self.__m_index,
                DeviceJsonKeys.NAME: self.m_name,
                DeviceJsonKeys.HOST_API: self.__m_host_api.value,
                DeviceJsonKeys.DIRECTION: self.__m_direction.value,
                DeviceJsonKeys.MAX_INPUT_CHANNELS: self.__m_max_in_channels,
                DeviceJsonKeys.MAX_OUTPUT_CHANNELS: self.__m_max_out_channels,
                DeviceJsonKeys.SUPPORTED_RATES: list(self.__m_supported_rates),
                DeviceJsonKeys.IS_DEFAULT: self.__m_is_default,
            }
            if self.m_is_input_capable():
                lat_s = self.m_get_default_input_latency_s()
                rec = self.m_get_recommended_buffer_size()
                payload[DeviceJsonKeys.DEFAULT_INPUT_LATENCY_MS] = (
                    round(lat_s * 1000.0, 2) if lat_s > 0.0 else None
                )
                payload[DeviceJsonKeys.RECOMMENDED_BUFFER_SIZE] = (
                    rec.value if rec is not None else None
                )
            return payload
        except Exception:
            return {}
        finally:
            pass
