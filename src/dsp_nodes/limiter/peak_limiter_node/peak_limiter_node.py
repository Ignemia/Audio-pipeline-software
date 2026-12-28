"""Real-time Lookahead Brickwall True-Peak Limiter DSP node."""

from typing import cast

import numpy as np

from src.common import JsonNumber
from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    ILatencyReportingNode,
    NodeConfigMode,
    NodeIds,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp_math import BypassCrossfader, DspUnitConverter, ScratchBuffer
from src.dsp_nodes.limiter.enums import LimiterReactionMode
from src.dsp_nodes.limiter.limiter_constants import LimiterConstants
from src.dsp_nodes.limiter.limiter_param_keys import LimiterParamKeys
from src.dsp_nodes.limiter.limiter_parameter_config import LimiterParameterConfig
from src.dsp_nodes.limiter.peak_limiter_node.utils import Limiter_Publish_Telemetry
from src.dsp_output_controls import HeadroomMeter, LevelStageConstants, SafetyLimiter


class PeakLimiterNode(AudioNode, ILatencyReportingNode):
    """Lookahead brickwall True-Peak limiter node delegating DSP to SafetyLimiter."""

    def __init__(
        self,
        node_id: str = NodeIds.LIMITER,
        name: str = LimiterConstants.DEFAULT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        """Initialize PeakLimiterNode with SafetyLimiter engine and defaults."""
        try:
            super().__init__(
                node_id=node_id,
                name=name,
                sample_rate=sample_rate,
                implementation_status=implementation_status,
            )
            self.m_install_bypass_transition(BypassCrossfader(sample_rate))
            self.__m_reaction_mode: LimiterReactionMode = LimiterReactionMode.FAST
            self.__m_safety_limiter: SafetyLimiter = SafetyLimiter(
                sample_rate=sample_rate,
                ceiling_db=LimiterConstants.DEFAULT_CEILING_DB,
                release_ms=LimiterConstants.DEFAULT_RELEASE_MS,
                lookahead_ms=LimiterConstants.DEFAULT_LOOKAHEAD_MS,
                hold_ms=LimiterConstants.DEFAULT_HOLD_MS,
                true_peak=LimiterConstants.DEFAULT_TRUE_PEAK,
                auto_release=LimiterConstants.DEFAULT_AUTO_RELEASE,
            )
            self.__m_out_buf: np.ndarray = np.zeros(
                LimiterConstants.INITIAL_SCRATCH_CAPACITY, dtype=np.float32
            )
            if not self.__m_init_default_parameters():
                raise RuntimeError("Failed initializing default PeakLimiterNode parameters")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing PeakLimiterNode: {exc}") from exc
        finally:
            pass

    def __m_init_default_parameters(self) -> bool:
        """Restore calibrated default parameters and configure SafetyLimiter."""
        try:
            self.__m_reaction_mode = LimiterReactionMode.FAST
            limiter = self.__m_safety_limiter
            results: list[ServiceResult[float] | ServiceResult[bool]] = [
                limiter.m_set_ceiling_db(LimiterConstants.DEFAULT_CEILING_DB),
                limiter.m_set_release_ms(LimiterConstants.DEFAULT_RELEASE_MS),
                limiter.m_set_lookahead_ms(LimiterConstants.DEFAULT_LOOKAHEAD_MS),
                limiter.m_set_hold_ms(LimiterConstants.DEFAULT_HOLD_MS),
                limiter.m_set_true_peak(LimiterConstants.DEFAULT_TRUE_PEAK),
                limiter.m_set_auto_release(LimiterConstants.DEFAULT_AUTO_RELEASE),
            ]
            if any(result.m_is_err() for result in results):
                return False
            self.m_parameters = {
                LimiterParamKeys.CEILING: LimiterConstants.DEFAULT_CEILING_DB,
                LimiterParamKeys.RELEASE: LimiterConstants.DEFAULT_RELEASE_MS,
                LimiterParamKeys.LOOKAHEAD: LimiterConstants.DEFAULT_LOOKAHEAD_MS,
                LimiterParamKeys.HOLD_MS: LimiterConstants.DEFAULT_HOLD_MS,
                LimiterParamKeys.REACTION_MODE: self.__m_reaction_mode.value,
                LimiterParamKeys.TRUE_PEAK: LimiterConstants.DEFAULT_TRUE_PEAK,
                LimiterParamKeys.AUTO_RELEASE: LimiterConstants.DEFAULT_AUTO_RELEASE,
            }
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_switch_reaction_mode(self, mode: LimiterReactionMode) -> bool:
        """Set the times of another mode; the mode is shown only if all of them were taken."""
        try:
            if mode == self.__m_reaction_mode:
                return True
            timing = LimiterConstants.TIMINGS[mode]
            results = [
                self.__m_safety_limiter.m_set_release_ms(timing.m_release_ms),
                self.__m_safety_limiter.m_set_lookahead_ms(timing.m_lookahead_ms),
                self.__m_safety_limiter.m_set_hold_ms(timing.m_hold_ms),
            ]
            if any(result.m_is_err() for result in results):
                return False
            self.m_parameters[LimiterParamKeys.RELEASE] = timing.m_release_ms
            self.m_parameters[LimiterParamKeys.LOOKAHEAD] = timing.m_lookahead_ms
            self.m_parameters[LimiterParamKeys.HOLD_MS] = timing.m_hold_ms
            self.__m_reaction_mode = mode
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_is_timing_echo(self, params: dict[str, object]) -> bool:
        """Return True when params echo every present timing key's current value."""
        try:
            present = [key for key in LimiterParamKeys.TIMING_KEYS if key in params]
            if not present:
                return False
            return all(
                JsonNumber.s_Float(params[key]) == self.m_parameters[key] for key in present
            )
        except Exception:
            return False
        finally:
            pass

    def m_get_latency_samples(self) -> int:
        """Return exact integer audio delay alignment in samples."""
        try:
            return self.__m_safety_limiter.m_get_latency_samples()
        except Exception:
            return 0
        finally:
            pass

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Reconfigure SafetyLimiter for updated sample rate."""
        try:
            res = super().m_set_sample_rate(sample_rate)
            if res.m_is_err():
                return res
            self.__m_safety_limiter.m_configure(self.m_sample_rate)
            return res
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Sample rate change failed: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_apply_parameter_batch(
        self,
        params: dict[str, object],
        enabled: bool | None = None,
        mode: NodeConfigMode | None = None,
    ) -> ServiceResult[bool]:
        """Apply a parameter batch treating reactionMode as a macro preset."""
        try:
            if LimiterParamKeys.REACTION_MODE not in params:
                return super().m_apply_parameter_batch(params, enabled=enabled, mode=mode)
            parsed_mode = LimiterReactionMode.s_TryFromStr(params[LimiterParamKeys.REACTION_MODE])
            if parsed_mode is None:
                return ServiceResult.s_Err(
                    LimiterConstants.MSG_INVALID_REACTION_MODE,
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            validation = self.m_validate_parameter_batch(params)
            if validation.m_is_err():
                return validation
            forwarded = params
            if parsed_mode != self.__m_reaction_mode and self.__m_is_timing_echo(params):
                forwarded = {
                    key: value
                    for key, value in params.items()
                    if key not in LimiterParamKeys.TIMING_KEYS
                }
            if not self.__m_switch_reaction_mode(parsed_mode):
                return ServiceResult.s_Err(
                    LimiterConstants.MSG_REACTION_MODE_NOT_SET, code=StatusCode.ERROR, data=False
                )
            return super().m_apply_parameter_batch(forwarded, enabled=enabled, mode=mode)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Batch update failed: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free validation mirroring m_set_parameter."""
        try:
            check = LimiterParameterConfig.s_Parse(param_name, value)
            if check.m_is_err():
                return ServiceResult.s_Err(
                    check.m_get_message(), code=check.m_get_code(), data=False
                )
            return super().m_validate_parameter(param_name, value)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Validation error: {exc}", code=StatusCode.INVALID_PARAMETER, data=False
            )
        finally:
            pass

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate and forward limiter parameter to SafetyLimiter."""
        try:
            parsed = LimiterParameterConfig.s_Parse(param_name, value)
            if parsed.m_is_err():
                return ServiceResult.s_Err(
                    parsed.m_get_message(), code=parsed.m_get_code(), data=False
                )
            scalar_map = {
                LimiterParamKeys.CEILING: self.__m_safety_limiter.m_set_ceiling_db,
                LimiterParamKeys.RELEASE: self.__m_safety_limiter.m_set_release_ms,
                LimiterParamKeys.LOOKAHEAD: self.__m_safety_limiter.m_set_lookahead_ms,
                LimiterParamKeys.HOLD_MS: self.__m_safety_limiter.m_set_hold_ms,
                LimiterParamKeys.TRUE_PEAK: self.__m_safety_limiter.m_set_true_peak,
                LimiterParamKeys.AUTO_RELEASE: self.__m_safety_limiter.m_set_auto_release,
            }
            if param_name in scalar_map:
                res = scalar_map[param_name](parsed.m_get_data())
                val = res.m_get_data()
                if res.m_is_err() or val is None:
                    return ServiceResult.s_Err(
                        res.m_get_message(), code=res.m_get_code(), data=False
                    )
                return super().m_set_parameter(param_name, val)

            if param_name == LimiterParamKeys.REACTION_MODE:
                parsed_mode = cast(LimiterReactionMode, parsed.m_get_data())
                if not self.__m_switch_reaction_mode(parsed_mode):
                    return ServiceResult.s_Err(
                        LimiterConstants.MSG_REACTION_MODE_NOT_SET,
                        code=StatusCode.ERROR,
                        data=False,
                    )
                return super().m_set_parameter(param_name, parsed_mode.value)

            return super().m_set_parameter(param_name, value)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed setting limiter parameter: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_clear_parameters(self) -> bool:
        """Restore calibrated default parameters and reset SafetyLimiter before hydration."""
        try:
            res = super().m_clear_parameters()
            restored = self.__m_init_default_parameters()
            was_reset = self.m_reset()
            return res and restored and was_reset
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset SafetyLimiter delay, detector, smoother, and publish idle telemetry."""
        try:
            base_ok = super().m_reset()
            limiter_ok = self.__m_safety_limiter.m_reset()
            idle_ok = Limiter_Publish_Telemetry(
                self.m_telemetry,
                self.__m_safety_limiter,
                self.__m_reaction_mode,
                HeadroomMeter.s_HeadroomDb(self.__m_out_buf, 0),  # no samples: silence
            )
            return base_ok and limiter_ok and idle_ok
        except Exception:
            return False
        finally:
            pass

    def m_prepare_resume(self) -> int:
        """Clear the lookahead and gain state from before a bypass; refill the lookahead."""
        try:
            if not self.__m_safety_limiter.m_reset():
                raise RuntimeError("SafetyLimiter was not reset")
            return self.m_get_latency_samples()
        except Exception as exc:
            raise RuntimeError(f"PeakLimiterNode resume failed: {exc}") from exc
        finally:
            pass

    def m_create_audition_clone(self) -> AudioNode:
        """Create an isolated shadow copy sharing configuration."""
        try:
            return self.m_clone_by_construction()
        except Exception as exc:
            raise RuntimeError(f"Failed cloning PeakLimiterNode: {exc}") from exc
        finally:
            pass

    def m_fault_fallback(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Return a finite copy hard-clamped to full scale in the preallocated output scratch."""
        try:
            block_length = int(audio_buffer.shape[0])
            if audio_buffer.ndim != 1:
                return np.zeros_like(audio_buffer)
            self.__m_out_buf = ScratchBuffer.s_Ensure(self.__m_out_buf, block_length, fill=0.0)
            safe = self.__m_out_buf[:block_length]
            DspUnitConverter.s_SanitizeInto(audio_buffer, safe)
            np.clip(
                safe,
                -LevelStageConstants.SAFETY_LIMIT,
                LevelStageConstants.SAFETY_LIMIT,
                out=safe,
            )
            return safe
        except Exception:
            return np.zeros_like(audio_buffer)
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Process audio block through lookahead True-Peak limiter and emit telemetry."""
        try:
            block_length = int(audio_buffer.shape[0])
            if block_length <= 0:
                return audio_buffer
            self.__m_out_buf = ScratchBuffer.s_Ensure(
                self.__m_out_buf,
                max(block_length, LimiterConstants.INITIAL_SCRATCH_CAPACITY),
                fill=0.0,
            )
            out_view = self.__m_out_buf[:block_length]
            DspUnitConverter.s_SanitizeInto(audio_buffer, out_view)
            if not self.__m_safety_limiter.m_process_inplace(out_view, block_length):
                raise RuntimeError("SafetyLimiter.m_process_inplace reported failure")
            headroom = HeadroomMeter.s_HeadroomDb(out_view, block_length)
            Limiter_Publish_Telemetry(
                self.m_telemetry,
                self.__m_safety_limiter,
                self.__m_reaction_mode,
                headroom,
            )
            return out_view
        except Exception as exc:
            raise RuntimeError(f"PeakLimiterNode processing failed: {exc}") from exc
        finally:
            pass
