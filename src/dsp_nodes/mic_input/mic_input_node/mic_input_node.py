"""Mic Input conditioning node (5 Hz DC blocker, smoothed trim, polarity invert)."""

import numpy as np

from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    NodeIds,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp_math import (
    BypassCrossfader,
    DcBlockerFilter,
    DspConstants,
    DspPrimitiveConstants,
    DspUnitConverter,
    DspValueValidator,
    ScratchBuffer,
)
from src.dsp_nodes.io_common import (
    IoNodeConstants,
    IoNodeParamKeys,
    IoNodeTelemetryKeys,
)
from src.dsp_output_controls import GainStage, GainStageConfig, LevelStageConstants


class MicInputNode(AudioNode):
    """Pre-chain vocal conditioning: 5 Hz DC blocker, smoothed +-24 dB trim, and 180 deg invert."""

    def __init__(
        self,
        node_id: str = NodeIds.INPUT,
        name: str = IoNodeConstants.DEFAULT_INPUT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        """Initialize MicInputNode with DC blocker, gain stage, and scratch buffers."""
        try:
            super().__init__(
                node_id=node_id,
                name=name,
                sample_rate=sample_rate,
                implementation_status=implementation_status,
            )
            self.m_install_bypass_transition(BypassCrossfader(sample_rate))
            self.__m_dc_block: bool = True
            self.__m_dc_filter: DcBlockerFilter = DcBlockerFilter(
                sample_rate=sample_rate,
                cutoff_hz=IoNodeConstants.DC_CUTOFF_HZ,
            )
            self.__m_gain: GainStage = GainStage(
                sample_rate,
                GainStageConfig(
                    IoNodeConstants.MIN_GAIN_DB,
                    IoNodeConstants.MAX_GAIN_DB,
                    IoNodeConstants.DEFAULT_SMOOTH_MS,
                    IoNodeConstants.MAX_SMOOTH_MS,
                    IoNodeConstants.MSG_INVALID_GAIN,
                    IoNodeConstants.MSG_INVALID_SMOOTH,
                ),
            )
            cap = IoNodeConstants.INITIAL_SCRATCH_CAPACITY
            self.__m_scratch: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.__m_out_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
            if not self.__m_init_default_parameters():
                raise RuntimeError("Failed initializing default MicInputNode parameters")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing MicInputNode: {exc}") from exc
        finally:
            pass

    def __m_init_default_parameters(self) -> bool:
        """Populate canonical default dictionary values."""
        try:
            self.__m_dc_block = True
            self.__m_dc_filter.m_configure(
                sample_rate=self.m_sample_rate, cutoff_hz=IoNodeConstants.DC_CUTOFF_HZ
            )
            self.__m_gain.m_restore_defaults()
            self.m_parameters[IoNodeParamKeys.DEV] = IoNodeConstants.DEFAULT_INPUT_DEV
            self.m_parameters[IoNodeParamKeys.TRIM] = self.__m_gain.m_get_gain_db()
            self.m_parameters[IoNodeParamKeys.DC_BLOCK] = self.__m_dc_block
            self.m_parameters[IoNodeParamKeys.PHASE_INVERT] = self.__m_gain.m_get_invert()
            self.m_parameters[IoNodeParamKeys.GAIN_SMOOTH_MS] = self.__m_gain.m_get_smooth_ms()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_ensure_scratch_capacity(self, block_len: int) -> bool:
        """Grow pre-allocated scratch buffers only when block size exceeds capacity."""
        try:
            self.__m_scratch = ScratchBuffer.s_Ensure(self.__m_scratch, block_len)
            self.__m_out_buf = ScratchBuffer.s_Ensure(self.__m_out_buf, block_len)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_dc_filter(self) -> DcBlockerFilter:
        """Return backing DcBlockerFilter instance."""
        try:
            return self.__m_dc_filter
        except Exception as exc:
            raise RuntimeError(f"Failed accessing DcBlockerFilter: {exc}") from exc
        finally:
            pass

    def m_get_last_output_buffer(self) -> np.ndarray:
        """Return backing output scratch buffer holding the last processed block."""
        try:
            return self.__m_out_buf
        except Exception as exc:
            raise RuntimeError(f"Failed accessing MicInputNode output buffer: {exc}") from exc
        finally:
            pass

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Reconfigure DC blocker and smoother coefficients on sample rate change."""
        try:
            res = super().m_set_sample_rate(sample_rate)
            if res.m_is_ok():
                self.__m_dc_filter.m_configure(
                    sample_rate=self.m_sample_rate,
                    cutoff_hz=IoNodeConstants.DC_CUTOFF_HZ,
                )
                self.__m_gain.m_configure(self.m_sample_rate)
            return res
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Sample rate update failed: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_clear_parameters(self) -> bool:
        """Reset cached conditioning fields and parameter map back to defaults before hydration."""
        try:
            res = super().m_clear_parameters()
            self.__m_dc_block = True
            self.__m_gain.m_restore_defaults()
            self.__m_dc_filter.m_reset()
            return res
        except Exception:
            return False
        finally:
            pass

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free check of m_set_parameter: a batch is checked before any is set."""
        try:
            if param_name in IoNodeParamKeys.INPUT_GAIN_ALIASES:
                parsed = self.__m_gain.m_validate_gain_db(value)
            elif param_name in (IoNodeParamKeys.DC_BLOCK, IoNodeParamKeys.PHASE_INVERT):
                parsed = DspValueValidator.s_ParseBool(
                    value, DspPrimitiveConstants.MSG_INVALID_PARAM_BOOL.format(name=param_name)
                )
            elif param_name == IoNodeParamKeys.GAIN_SMOOTH_MS:
                parsed = self.__m_gain.m_validate_smooth_ms(value)
            else:
                return super().m_validate_parameter(param_name, value)
            if parsed.m_is_err() or parsed.m_get_data() is None:
                return ServiceResult.s_Err(
                    parsed.m_get_message(), code=parsed.m_get_code(), data=False
                )
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.INVALID_PARAMETER, False)
        finally:
            pass

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate and apply trim, dcBlock, phaseInvert, gainSmoothMs, or device label."""
        try:
            if param_name in IoNodeParamKeys.INPUT_GAIN_ALIASES:
                gain_res = self.__m_gain.m_set_gain_db(value)
                numeric = gain_res.m_get_data()
                if gain_res.m_is_err() or numeric is None:
                    return ServiceResult.s_Err(
                        gain_res.m_get_message(), code=gain_res.m_get_code(), data=False
                    )
                for alias in IoNodeParamKeys.INPUT_GAIN_ALIASES:
                    if alias != IoNodeParamKeys.TRIM:
                        self.m_parameters.pop(alias, None)
                return super().m_set_parameter(IoNodeParamKeys.TRIM, numeric)

            if param_name == IoNodeParamKeys.DC_BLOCK:
                parsed_b = DspValueValidator.s_ParseBool(
                    value, DspPrimitiveConstants.MSG_INVALID_PARAM_BOOL.format(name=param_name)
                )
                flag = parsed_b.m_get_data()
                if parsed_b.m_is_err() or flag is None:
                    return ServiceResult.s_Err(
                        parsed_b.m_get_message(), code=parsed_b.m_get_code(), data=False
                    )
                self.__m_dc_block = flag
                return super().m_set_parameter(param_name, flag)

            if param_name == IoNodeParamKeys.PHASE_INVERT:
                parsed_p = DspValueValidator.s_ParseBool(
                    value, DspPrimitiveConstants.MSG_INVALID_PARAM_BOOL.format(name=param_name)
                )
                inv = parsed_p.m_get_data()
                if parsed_p.m_is_err() or inv is None:
                    return ServiceResult.s_Err(
                        parsed_p.m_get_message(), code=parsed_p.m_get_code(), data=False
                    )
                self.__m_gain.m_set_invert(inv)
                return super().m_set_parameter(param_name, inv)

            if param_name == IoNodeParamKeys.GAIN_SMOOTH_MS:
                smooth_res = self.__m_gain.m_set_smooth_ms(value)
                ms_val = smooth_res.m_get_data()
                if smooth_res.m_is_err() or ms_val is None:
                    return ServiceResult.s_Err(
                        smooth_res.m_get_message(), code=smooth_res.m_get_code(), data=False
                    )
                return super().m_set_parameter(param_name, ms_val)

            return super().m_set_parameter(param_name, value)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed setting MicInput parameter: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset DC blocker state and snap gain smoother cleanly to target."""
        try:
            super().m_reset()
            self.__m_dc_filter.m_reset()
            self.__m_gain.m_reset()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_create_audition_clone(self) -> AudioNode:
        """Create an isolated stateful clone for AuditionShadowPool."""
        try:
            return self.m_clone_by_construction()
        except Exception as exc:
            raise RuntimeError(f"Failed cloning MicInputNode: {exc}") from exc
        finally:
            pass

    def m_fault_fallback(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Fail safe on fault: sanitized, never louder than the trim setting, in [-1, 1]."""
        try:
            n = int(audio_buffer.shape[0])
            if audio_buffer.ndim != 1:
                return np.zeros_like(audio_buffer)
            self.__m_out_buf = ScratchBuffer.s_Ensure(self.__m_out_buf, n)
            safe = self.__m_out_buf[:n]
            DspUnitConverter.s_SanitizeInto(audio_buffer, safe)
            gain = DspUnitConverter.s_DbToLinear(self.__m_gain.m_get_gain_db())
            np.multiply(safe, min(DspConstants.UNITY, gain), out=safe)
            limit = LevelStageConstants.SAFETY_LIMIT
            np.clip(safe, -limit, limit, out=safe)
            return safe
        except Exception:
            return np.zeros_like(audio_buffer)
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Scrub NaN/Inf, apply 5 Hz DC blocker, multiply by smoothed signed gain ramp."""
        try:
            n = int(audio_buffer.shape[0])
            if n <= 0:
                return audio_buffer
            if not self.__m_ensure_scratch_capacity(n):
                return audio_buffer
            DspUnitConverter.s_SanitizeInto(audio_buffer, self.__m_scratch)
            if self.__m_dc_block:
                self.__m_dc_filter.m_process_into(self.__m_scratch[:n], self.__m_out_buf)
            else:
                np.copyto(self.__m_out_buf[:n], self.__m_scratch[:n], casting="unsafe")

            if not self.__m_gain.m_process_inplace(self.__m_out_buf, n):
                raise RuntimeError("GainStage.m_process_inplace reported failure")

            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.TRIM_DB, self.__m_gain.m_get_gain_db()
            )
            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.DC_BLOCK, self.__m_dc_block
            )
            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.PHASE_INVERT, self.__m_gain.m_get_invert()
            )
            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.GAIN_SMOOTH_MS, self.__m_gain.m_get_smooth_ms()
            )
            dc_est = (
                round(
                    self.__m_dc_filter.m_get_dc_estimate(),
                    DspBaseConstants.TELEMETRY_OFFSET_DECIMALS,
                )
                if self.__m_dc_block
                else DspConstants.ZERO
            )
            self.m_telemetry.m_set_custom_metric(IoNodeTelemetryKeys.DC_OFFSET_EST, dc_est)
            return self.__m_out_buf[:n]
        except Exception as exc:
            raise RuntimeError(f"MicInputNode processing failed: {exc}") from exc
        finally:
            pass
