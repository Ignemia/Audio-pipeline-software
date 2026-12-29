"""Immutable validated configuration snapshot for AudioEngineService."""

from dataclasses import dataclass, replace

from src.audio.audio_engine_constants import AudioEngineConstants
from src.audio.audio_engine_json_keys import AudioEngineJsonKeys
from src.audio.enums import BufferSizePreset, MonitorOutputTarget
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import (
    DspBaseConstants,
    SampleRateRange,
    ServiceResult,
    StatusCode,
    TimeUnitConstants,
)


@dataclass(frozen=True)
class AudioEngineConfig:
    """Immutable validated configuration snapshot for AudioEngineService.

    m_input_device_index None is the default device of the operating system. m_sample_rate is
    the DSP rate, m_input_sample_rate the microphone's; left out, it is the DSP rate.
    """

    m_input_device_index: int | None = None
    m_sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE
    m_input_sample_rate: int = AudioEngineConstants.INPUT_RATE_OF_THE_ENGINE
    m_buffer_size: BufferSizePreset = BufferSizePreset.LOW_LATENCY
    m_monitor_target: MonitorOutputTarget = MonitorOutputTarget.BROWSER_PAGE
    m_monitor_enabled: bool = False

    def __post_init__(self) -> bool:
        """Give the microphone the DSP rate when none was named."""
        try:
            if self.m_input_sample_rate == AudioEngineConstants.INPUT_RATE_OF_THE_ENGINE:
                object.__setattr__(self, "m_input_sample_rate", self.m_sample_rate)
            return True
        except Exception as exc:
            raise RuntimeError(f"Failed initializing AudioEngineConfig: {exc}") from exc
        finally:
            pass

    def m_get_buffer_size_samples(self) -> int:
        """Return block size in samples (power of two from 64 to 8192)."""
        try:
            return self.m_buffer_size.value
        except Exception:
            return BufferSizePreset.LOW_LATENCY.value
        finally:
            pass

    def m_get_deadline_us(self) -> float:
        """Return the time one microphone block lasts, the real-time deadline, in microseconds."""
        try:
            return (
                float(self.m_buffer_size.value) / float(self.m_input_sample_rate)
            ) * TimeUnitConstants.US_PER_SEC
        except Exception:
            return 0.0
        finally:
            pass

    def m_differs_only_in_monitor(self, other: "AudioEngineConfig") -> bool:
        """Return True when the two differ at most in where or whether users hear themselves."""
        try:
            with_other_monitor = replace(
                self,
                m_monitor_target=other.m_monitor_target,
                m_monitor_enabled=other.m_monitor_enabled,
            )
            return self != other and with_other_monitor == other
        except Exception:
            return False
        finally:
            pass

    def m_validate(self) -> ServiceResult[bool]:
        """Validate sample rates and buffer preset constraints."""
        try:
            if not SampleRateRange.s_Contains(self.m_sample_rate):
                return ServiceResult.s_Err(
                    AudioEngineConstants.MSG_SAMPLE_RATE_BOUNDS.format(
                        sample_rate=self.m_sample_rate
                    ),
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            if not SampleRateRange.s_Contains(self.m_input_sample_rate):
                return ServiceResult.s_Err(
                    AudioEngineConstants.MSG_INPUT_RATE_BOUNDS.format(
                        sample_rate=self.m_input_sample_rate
                    ),
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_CONFIG_VALID)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.ENGINE, data=False)
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize active engine configuration for GET /api/state."""
        try:
            return {
                AudioEngineJsonKeys.INPUT_DEVICE_INDEX: self.m_input_device_index,
                AudioEngineJsonKeys.SAMPLE_RATE: self.m_sample_rate,
                AudioEngineJsonKeys.INPUT_SAMPLE_RATE: self.m_input_sample_rate,
                AudioEngineJsonKeys.BUFFER_SIZE: self.m_buffer_size.value,
                AudioEngineJsonKeys.DEADLINE_US: round(self.m_get_deadline_us(), 2),
                AudioEngineJsonKeys.MONITOR_TARGET: self.m_monitor_target.value,
                AudioEngineJsonKeys.MONITOR_ENABLED: self.m_monitor_enabled,
            }
        except Exception:
            return {}
        finally:
            pass

