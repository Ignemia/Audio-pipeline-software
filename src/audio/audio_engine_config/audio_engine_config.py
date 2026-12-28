"""Immutable validated configuration snapshot for AudioEngineService."""

from typing import Any

from src.audio.audio_engine_constants import AudioEngineConstants
from src.audio.audio_engine_json_keys import AudioEngineJsonKeys
from src.audio.enums import BufferSizePreset, MonitorOutputTarget
from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode


class AudioEngineConfig:
    """Immutable validated configuration snapshot for AudioEngineService."""

    def __init__(
        self,
        input_device_index: int | None = None,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        input_sample_rate: int | None = None,
        buffer_size: BufferSizePreset = BufferSizePreset.LOW_LATENCY,
        monitor_target: MonitorOutputTarget = MonitorOutputTarget.BROWSER_PAGE,
        monitor_enabled: bool = False,
    ) -> None:
        """Initialize engine configuration snapshot fields."""
        try:
            self.__m_input_device_index: int | None = input_device_index
            self.__m_sample_rate: int = sample_rate
            self.__m_input_sample_rate: int = (
                input_sample_rate if input_sample_rate is not None else sample_rate
            )
            self.__m_buffer_size: BufferSizePreset = buffer_size
            self.__m_monitor_target: MonitorOutputTarget = monitor_target
            self.__m_monitor_enabled: bool = monitor_enabled
        except Exception as exc:
            raise RuntimeError(f"Failed initializing AudioEngineConfig: {exc}") from exc
        finally:
            pass

    def m_get_input_device_index(self) -> int | None:
        """Return target hardware microphone device index (None = OS default)."""
        try:
            return self.__m_input_device_index
        except Exception:
            return None
        finally:
            pass

    def m_get_sample_rate(self) -> int:
        """Return internal DSP sample rate in Hz."""
        try:
            return self.__m_sample_rate
        except Exception:
            return DspBaseConstants.DEFAULT_SAMPLE_RATE
        finally:
            pass

    def m_get_input_sample_rate(self) -> int:
        """Return hardware microphone capture sample rate in Hz."""
        try:
            return self.__m_input_sample_rate
        except Exception:
            return DspBaseConstants.DEFAULT_SAMPLE_RATE
        finally:
            pass

    def m_get_buffer_size_preset(self) -> BufferSizePreset:
        """Return BufferSizePreset enum."""
        try:
            return self.__m_buffer_size
        except Exception:
            return BufferSizePreset.LOW_LATENCY
        finally:
            pass

    def m_get_buffer_size_samples(self) -> int:
        """Return block size in samples (power of two from 64 to 8192)."""
        try:
            return self.__m_buffer_size.value
        except Exception:
            return BufferSizePreset.LOW_LATENCY.value
        finally:
            pass

    def m_get_monitor_target(self) -> MonitorOutputTarget:
        """Return monitor audio routing destination."""
        try:
            return self.__m_monitor_target
        except Exception:
            return MonitorOutputTarget.BROWSER_PAGE
        finally:
            pass

    def m_is_monitor_enabled(self) -> bool:
        """Return True if live monitoring is enabled."""
        try:
            return self.__m_monitor_enabled
        except Exception:
            return False
        finally:
            pass

    def m_get_deadline_us(self) -> float:
        """Return the time one microphone block lasts, the real-time deadline, in microseconds."""
        try:
            return (
                float(self.__m_buffer_size.value) / float(self.__m_input_sample_rate)
            ) * DspBaseConstants.US_PER_SEC
        except Exception:
            return 0.0
        finally:
            pass

    def m_with(self, **changes: Any) -> "AudioEngineConfig":
        """Return a copy with the named constructor values replaced; every other one is kept.

        An unknown name raises, so that a mistyped change is not lost without a sign.
        """
        try:
            values: dict[str, Any] = {
                "input_device_index": self.__m_input_device_index,
                "sample_rate": self.__m_sample_rate,
                "input_sample_rate": self.__m_input_sample_rate,
                "buffer_size": self.__m_buffer_size,
                "monitor_target": self.__m_monitor_target,
                "monitor_enabled": self.__m_monitor_enabled,
            }
            values.update(changes)
            return AudioEngineConfig(**values)
        except Exception as exc:
            raise RuntimeError(f"Failed copying AudioEngineConfig: {exc}") from exc
        finally:
            pass

    def m_with_monitoring(self, enabled: bool) -> "AudioEngineConfig":
        """Return a new AudioEngineConfig with updated monitor_enabled flag."""
        try:
            return self.m_with(monitor_enabled=enabled)
        except Exception:
            return self
        finally:
            pass

    def m_with_monitor_target(self, target: MonitorOutputTarget) -> "AudioEngineConfig":
        """Return a new AudioEngineConfig routing the monitor to target (browser or hardware)."""
        try:
            return self.m_with(monitor_target=target)
        except Exception:
            return self
        finally:
            pass

    def m_equals_engine_settings(self, other: "AudioEngineConfig") -> bool:
        """Return True if all real-time stream configuration fields match other."""
        try:
            return (
                self.__m_input_device_index == other.__m_input_device_index
                and self.__m_sample_rate == other.__m_sample_rate
                and self.__m_input_sample_rate == other.__m_input_sample_rate
                and self.__m_buffer_size == other.__m_buffer_size
                and self.__m_monitor_target == other.__m_monitor_target
                and self.__m_monitor_enabled == other.__m_monitor_enabled
            )
        except Exception:
            return False
        finally:
            pass

    def m_validate(self) -> ServiceResult[bool]:
        """Validate sample rates and buffer preset constraints."""
        try:
            if (
                self.__m_sample_rate < DspBaseConstants.MIN_SAMPLE_RATE
                or self.__m_sample_rate > DspBaseConstants.MAX_SAMPLE_RATE
            ):
                return ServiceResult.s_Err(
                    AudioEngineConstants.MSG_SAMPLE_RATE_BOUNDS.format(
                        sample_rate=self.__m_sample_rate
                    ),
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            if (
                self.__m_input_sample_rate < DspBaseConstants.MIN_SAMPLE_RATE
                or self.__m_input_sample_rate > DspBaseConstants.MAX_SAMPLE_RATE
            ):
                return ServiceResult.s_Err(
                    AudioEngineConstants.MSG_INPUT_RATE_BOUNDS.format(
                        sample_rate=self.__m_input_sample_rate
                    ),
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_CONFIG_VALID)
        except Exception as exc:
            return ServiceResult.s_Err(f"AudioEngineConfig error: {exc}", data=False)
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize active engine configuration for GET /api/state."""
        try:
            return {
                AudioEngineJsonKeys.INPUT_DEVICE_INDEX: self.__m_input_device_index,
                AudioEngineJsonKeys.SAMPLE_RATE: self.__m_sample_rate,
                AudioEngineJsonKeys.INPUT_SAMPLE_RATE: self.__m_input_sample_rate,
                AudioEngineJsonKeys.BUFFER_SIZE: self.__m_buffer_size.value,
                AudioEngineJsonKeys.DEADLINE_US: round(self.m_get_deadline_us(), 2),
                AudioEngineJsonKeys.MONITOR_TARGET: self.__m_monitor_target.value,
                AudioEngineJsonKeys.MONITOR_ENABLED: self.__m_monitor_enabled,
            }
        except Exception:
            return {}
        finally:
            pass

