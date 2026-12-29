"""Immutable descriptor representing a single hardware audio endpoint."""

from dataclasses import dataclass

from src.audio.device_json_keys import DeviceJsonKeys
from src.audio.enums import AudioDeviceDirection, BufferSizePreset, HostApiType
from src.dsp_core import DspBaseConstants, TimeUnitConstants


@dataclass(frozen=True)
class AudioDeviceInfo:
    """Immutable descriptor representing a single hardware audio endpoint."""

    m_index: int
    m_name: str
    m_host_api: HostApiType
    m_direction: AudioDeviceDirection
    m_max_input_channels: int
    m_max_output_channels: int
    m_supported_rates: tuple[int, ...]
    m_is_default: bool = False
    m_default_low_input_latency_s: float = 0.0
    m_default_high_input_latency_s: float = 0.0

    def __post_init__(self) -> bool:
        """Take a negative latency of a driver as unreported."""
        try:
            for name in ("m_default_low_input_latency_s", "m_default_high_input_latency_s"):
                object.__setattr__(self, name, max(0.0, getattr(self, name)))
            return True
        except Exception as exc:
            raise RuntimeError(f"Failed initializing AudioDeviceInfo: {exc}") from exc
        finally:
            pass

    def m_supports_rate(self, sample_rate_hz: int) -> bool:
        """Return True if sample_rate_hz is supported by this device."""
        try:
            return sample_rate_hz in self.m_supported_rates
        except Exception:
            return False
        finally:
            pass

    def m_pick_rate(self, wanted_rate_hz: int) -> int | None:
        """Return wanted_rate_hz if supported, else the first supported rate; None if unknown."""
        try:
            if self.m_supports_rate(wanted_rate_hz):
                return wanted_rate_hz
            return self.m_supported_rates[0] if self.m_supported_rates else None
        except Exception:
            return None
        finally:
            pass

    def m_is_input_capable(self) -> bool:
        """Return True if this device exposes at least one input channel."""
        try:
            return self.m_max_input_channels > 0
        except Exception:
            return False
        finally:
            pass

    def m_is_output_capable(self) -> bool:
        """Return True if this device exposes at least one output channel."""
        try:
            return self.m_max_output_channels > 0
        except Exception:
            return False
        finally:
            pass

    def m_get_default_input_latency_s(self) -> float:
        """Return preferred native input latency period in seconds (0.0 if unreported)."""
        try:
            if self.m_default_high_input_latency_s > 0.0:
                return self.m_default_high_input_latency_s
            return self.m_default_low_input_latency_s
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
                DeviceJsonKeys.INDEX: self.m_index,
                DeviceJsonKeys.NAME: self.m_name,
                DeviceJsonKeys.HOST_API: self.m_host_api.value,
                DeviceJsonKeys.DIRECTION: self.m_direction.value,
                DeviceJsonKeys.MAX_INPUT_CHANNELS: self.m_max_input_channels,
                DeviceJsonKeys.MAX_OUTPUT_CHANNELS: self.m_max_output_channels,
                DeviceJsonKeys.SUPPORTED_RATES: list(self.m_supported_rates),
                DeviceJsonKeys.IS_DEFAULT: self.m_is_default,
            }
            if self.m_is_input_capable():
                lat_s = self.m_get_default_input_latency_s()
                rec = self.m_get_recommended_buffer_size()
                payload[DeviceJsonKeys.DEFAULT_INPUT_LATENCY_MS] = (
                    round(lat_s * TimeUnitConstants.MS_PER_SEC, 2) if lat_s > 0.0 else None
                )
                payload[DeviceJsonKeys.RECOMMENDED_BUFFER_SIZE] = (
                    rec.value if rec is not None else None
                )
            return payload
        except Exception:
            return {}
        finally:
            pass
