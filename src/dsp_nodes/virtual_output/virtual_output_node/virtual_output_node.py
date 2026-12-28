"""Virtual Output node (smoothed gain, ceiling cap, clip counting, headroom)."""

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
    DspConstants,
    DspUnitConverter,
    ScratchBuffer,
)
from src.dsp_nodes.io_common import (
    IoNodeConstants,
    IoNodeParamKeys,
    IoNodeTelemetryKeys,
)
from src.dsp_output_controls import (
    CeilingCap,
    GainStage,
    GainStageConfig,
    HeadroomMeter,
    LevelStageConstants,
)


class VirtualOutputNode(AudioNode):
    """Post-chain master gain (+-24 dB) with smoothed outputCap and hard [-1, +1] guard."""

    def __init__(
        self,
        node_id: str = NodeIds.OUTPUT,
        name: str = IoNodeConstants.DEFAULT_OUTPUT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        """Initialize VirtualOutputNode with master gain stage and ceiling cap."""
        try:
            super().__init__(
                node_id=node_id,
                name=name,
                sample_rate=sample_rate,
                implementation_status=implementation_status,
            )
            self.m_install_bypass_transition(BypassCrossfader(sample_rate))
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
            self.__m_cap: CeilingCap = CeilingCap(
                sample_rate,
                IoNodeConstants.DEFAULT_SMOOTH_MS,
                IoNodeConstants.MSG_INVALID_CAP,
            )
            self.__m_out_buf: np.ndarray = np.zeros(
                IoNodeConstants.INITIAL_SCRATCH_CAPACITY, dtype=np.float32
            )
            if not self.__m_init_default_parameters():
                raise RuntimeError("Failed initializing default VirtualOutputNode parameters")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing VirtualOutputNode: {exc}") from exc
        finally:
            pass

    def __m_init_default_parameters(self) -> bool:
        """Initialize canonical master output parameters."""
        try:
            restored = [self.__m_gain.m_restore_defaults(), self.__m_cap.m_restore_defaults()]
            if not all(restored):
                return False
            self.m_parameters[IoNodeParamKeys.DEST] = IoNodeConstants.DEFAULT_OUTPUT_DEST
            self.m_parameters[IoNodeParamKeys.GAIN] = self.__m_gain.m_get_gain_db()
            self.m_parameters[IoNodeParamKeys.OUTPUT_CAP] = self.__m_cap.m_get_cap_db()
            self.m_parameters[IoNodeParamKeys.GAIN_SMOOTH_MS] = self.__m_gain.m_get_smooth_ms()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_ensure_scratch_capacity(self, block_len: int) -> bool:
        """Grow pre-allocated buffers only when block length increases."""
        try:
            self.__m_out_buf = ScratchBuffer.s_Ensure(self.__m_out_buf, block_len)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_clipped_samples(self) -> int:
        """Return cumulative sample count clipped at +-1.0 hardware boundary."""
        try:
            return self.__m_cap.m_get_total_clipped()
        except Exception:
            return 0
        finally:
            pass

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Reconfigure gain and ceiling smoothers on sample rate change."""
        try:
            res = super().m_set_sample_rate(sample_rate)
            if res.m_is_ok():
                self.__m_gain.m_configure(self.m_sample_rate)
                self.__m_cap.m_configure(self.m_sample_rate)
            return res
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Sample rate update failed: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_clear_parameters(self) -> bool:
        """Restore factory defaults cleanly prior to hydration or rollback."""
        try:
            res = super().m_clear_parameters()
            gain_ok = self.__m_gain.m_restore_defaults()
            cap_ok = self.__m_cap.m_restore_defaults()
            return res and gain_ok and cap_ok
        except Exception:
            return False
        finally:
            pass

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free check of m_set_parameter: a batch is checked before any is set."""
        try:
            if param_name in IoNodeParamKeys.OUTPUT_GAIN_ALIASES:
                parsed = self.__m_gain.m_validate_gain_db(value)
            elif param_name == IoNodeParamKeys.OUTPUT_CAP:
                parsed = self.__m_cap.m_validate_cap_db(value)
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
        """Validate and apply master gain, outputCap ceiling, gainSmoothMs, or dest."""
        try:
            if param_name in IoNodeParamKeys.OUTPUT_GAIN_ALIASES:
                gain_res = self.__m_gain.m_set_gain_db(value)
                numeric = gain_res.m_get_data()
                if gain_res.m_is_err() or numeric is None:
                    return ServiceResult.s_Err(
                        gain_res.m_get_message(), code=gain_res.m_get_code(), data=False
                    )
                for alias in IoNodeParamKeys.OUTPUT_GAIN_ALIASES:
                    if alias != IoNodeParamKeys.GAIN:
                        self.m_parameters.pop(alias, None)
                return super().m_set_parameter(IoNodeParamKeys.GAIN, numeric)

            if param_name == IoNodeParamKeys.OUTPUT_CAP:
                cap_res = self.__m_cap.m_set_cap_db(value)
                cap_db = cap_res.m_get_data()
                if cap_res.m_is_err() or cap_db is None:
                    return ServiceResult.s_Err(
                        cap_res.m_get_message(), code=cap_res.m_get_code(), data=False
                    )
                return super().m_set_parameter(param_name, cap_db)

            if param_name == IoNodeParamKeys.GAIN_SMOOTH_MS:
                smooth_res = self.__m_gain.m_set_smooth_ms(value)
                ms_val = smooth_res.m_get_data()
                if smooth_res.m_is_err() or ms_val is None:
                    return ServiceResult.s_Err(
                        smooth_res.m_get_message(), code=smooth_res.m_get_code(), data=False
                    )
                if not self.__m_cap.m_set_smooth_ms(ms_val):
                    return ServiceResult.s_Err(
                        "Output cap refused the smoothing time",
                        code=StatusCode.ERROR,
                        data=False,
                    )
                return super().m_set_parameter(param_name, ms_val)

            return super().m_set_parameter(param_name, value)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed setting VirtualOutput parameter: {exc}",
                code=StatusCode.ERROR,
                data=False,
            )
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset clip counter and snap smoothers cleanly."""
        try:
            base_ok = super().m_reset()
            gain_ok = self.__m_gain.m_reset()
            cap_ok = self.__m_cap.m_reset()
            return base_ok and gain_ok and cap_ok
        except Exception:
            return False
        finally:
            pass

    def m_create_audition_clone(self) -> AudioNode:
        """Create an independent clone for AuditionShadowPool."""
        try:
            return self.m_clone_by_construction()
        except Exception as exc:
            raise RuntimeError(f"Failed cloning VirtualOutputNode: {exc}") from exc
        finally:
            pass

    def m_fault_fallback(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Fail safe on fault: sanitized, never louder than the gain setting, capped."""
        try:
            block_length = int(audio_buffer.shape[0])
            if audio_buffer.ndim != 1:
                return np.zeros_like(audio_buffer)
            self.__m_out_buf = ScratchBuffer.s_Ensure(self.__m_out_buf, block_length)
            safe = self.__m_out_buf[:block_length]
            DspUnitConverter.s_SanitizeInto(audio_buffer, safe)
            gain = DspUnitConverter.s_DbToLinear(self.__m_gain.m_get_gain_db())
            np.multiply(safe, min(DspConstants.UNITY, gain), out=safe)
            limit = min(
                LevelStageConstants.SAFETY_LIMIT,
                DspUnitConverter.s_DbToLinear(self.__m_cap.m_get_cap_db()),
            )
            np.clip(safe, -limit, limit, out=safe)
            return safe
        except Exception:
            return np.zeros_like(audio_buffer)
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Apply smoothed master gain, enforce outputCap & +-1.0 guard, emit telemetry."""
        try:
            block_length = int(audio_buffer.shape[0])
            if block_length <= 0:
                return audio_buffer
            if not self.__m_ensure_scratch_capacity(block_length):
                return audio_buffer
            DspUnitConverter.s_SanitizeInto(audio_buffer, self.__m_out_buf)
            if not self.__m_gain.m_process_inplace(self.__m_out_buf, block_length):
                raise RuntimeError("GainStage.m_process_inplace reported failure")
            if not self.__m_cap.m_process_inplace(self.__m_out_buf, block_length):
                raise RuntimeError("CeilingCap.m_process_inplace reported failure")

            headroom_db = HeadroomMeter.s_HeadroomDb(self.__m_out_buf, block_length)
            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.GAIN_DB, self.__m_gain.m_get_gain_db()
            )
            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.OUTPUT_CAP_DBFS, self.__m_cap.m_get_cap_db()
            )
            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.GAIN_SMOOTH_MS, self.__m_gain.m_get_smooth_ms()
            )
            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.CLIPPED_SAMPLES,
                float(self.__m_cap.m_get_total_clipped()),
            )
            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.IS_CLIPPING, self.__m_cap.m_get_last_clip_hits() > 0
            )
            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.CAP_ENGAGED, self.__m_cap.m_get_last_cap_hits() > 0
            )
            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.HEADROOM_DB,
                round(headroom_db, DspBaseConstants.TELEMETRY_DECIMALS),
            )
            return self.__m_out_buf[:block_length]
        except Exception as exc:
            raise RuntimeError(f"VirtualOutputNode processing failed: {exc}") from exc
        finally:
            pass
