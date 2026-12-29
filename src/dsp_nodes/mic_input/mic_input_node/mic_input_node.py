"""Mic Input conditioning node (5 Hz DC blocker, smoothed trim, polarity invert)."""

import numpy as np

from src.dsp_core import (
    BypassAction,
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
    DspValueValidator,
    SampleSanitizer,
    ScratchBuffer,
)
from src.dsp_nodes.io_common import (
    IoNodeConstants,
    IoNodeParamKeys,
    IoNodeTelemetryKeys,
)
from src.dsp_nodes.io_common.io_level_node import IoLevelNode


class MicInputNode(IoLevelNode):
    """Pre-chain vocal conditioning: 5 Hz DC blocker, smoothed +-24 dB trim, and 180 deg invert."""

    def __init__(
        self,
        node_id: str = NodeIds.INPUT,
        name: str = IoNodeConstants.DEFAULT_INPUT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        """Add the DC blocker and its switch to the common gain."""
        try:
            super().__init__(
                node_id=node_id,
                name=name,
                sample_rate=sample_rate,
                implementation_status=implementation_status,
                gain_keys=IoNodeParamKeys.INPUT_GAIN_ALIASES,
            )
            self.__m_dc_block: bool = True
            self.__m_dc_switch: BypassCrossfader = BypassCrossfader(sample_rate)
            self.__m_dc_filter: DcBlockerFilter = DcBlockerFilter(
                sample_rate=sample_rate,
                cutoff_hz=IoNodeConstants.DC_CUTOFF_HZ,
            )
            self.__m_scratch: np.ndarray = np.zeros(
                IoNodeConstants.INITIAL_SCRATCH_CAPACITY, dtype=np.float32
            )
            if not self.m_restore_default_parameters():
                raise RuntimeError("Failed initializing default MicInputNode parameters")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing MicInputNode: {exc}") from exc
        finally:
            pass

    def m_restore_default_parameters(self) -> bool:
        """Set and show the gain defaults, an active DC blocker and no device name."""
        try:
            self.__m_dc_block = True
            if not self.__m_configure_dc_filter() or not super().m_restore_default_parameters():
                return False
            self.m_parameters[IoNodeParamKeys.DEV] = IoNodeConstants.DEFAULT_INPUT_DEV
            self.m_parameters[IoNodeParamKeys.DC_BLOCK] = self.__m_dc_block
            self.m_parameters[IoNodeParamKeys.PHASE_INVERT] = self.m_gain.m_get_invert()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_configure_dc_filter(self) -> bool:
        """Design the DC blocker for the present sample rate; this also empties its memory."""
        try:
            return self.__m_dc_filter.m_configure(
                sample_rate=self.m_sample_rate, cutoff_hz=IoNodeConstants.DC_CUTOFF_HZ
            )
        except Exception:
            return False
        finally:
            pass

    def m_configure_parts(self) -> bool:
        """Give the present sample rate to the DC blocker and its switch."""
        try:
            switch_ok = self.__m_dc_switch.m_configure(self.m_sample_rate)
            return self.__m_configure_dc_filter() and switch_ok
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_ParseFlag(param_name: str, value: object) -> ServiceResult[bool]:
        """Return the parsed switch position or the reason of the refusal."""
        try:
            return DspValueValidator.s_ParseBool(
                value, DspPrimitiveConstants.MSG_INVALID_PARAM_BOOL.format(name=param_name)
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.INVALID_PARAMETER)
        finally:
            pass

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free check of m_set_parameter: a batch is checked before any is set."""
        try:
            if param_name not in (IoNodeParamKeys.DC_BLOCK, IoNodeParamKeys.PHASE_INVERT):
                return super().m_validate_parameter(param_name, value)
            parsed = self.c_ParseFlag(param_name, value)
            if parsed.m_is_err() or parsed.m_get_data() is None:
                return ServiceResult.s_Err(parsed.m_get_message(), parsed.m_get_code(), False)
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.INVALID_PARAMETER, False)
        finally:
            pass

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate and apply trim, dcBlock, phaseInvert, gainSmoothMs, or device label."""
        try:
            if param_name not in (IoNodeParamKeys.DC_BLOCK, IoNodeParamKeys.PHASE_INVERT):
                return super().m_set_parameter(param_name, value)
            parsed = self.c_ParseFlag(param_name, value)
            flag = parsed.m_get_data()
            if parsed.m_is_err() or flag is None:
                return ServiceResult.s_Err(parsed.m_get_message(), parsed.m_get_code(), False)
            if param_name == IoNodeParamKeys.DC_BLOCK:
                self.__m_dc_block = flag
            elif not self.m_gain.m_set_invert(flag):
                return ServiceResult.s_Err("Polarity was not applied", StatusCode.ERROR, False)
            return super().m_set_parameter(param_name, flag)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed setting MicInput parameter: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset DC blocker state and snap gain smoother cleanly to target."""
        try:
            base_ok = super().m_reset()
            filter_ok = self.__m_dc_filter.m_reset() and self.__m_dc_switch.m_reset()
            return base_ok and filter_ok
        except Exception:
            return False
        finally:
            pass

    def __m_block_dc(self, block_length: int) -> bool:
        """Write the sound with or without its DC offset; a switch blends the two."""
        try:
            raw = self.__m_scratch[:block_length]
            out = self.m_out_buf[:block_length]
            action = self.__m_dc_switch.m_begin_block(self.__m_dc_block)
            if action == BypassAction.PASSTHROUGH:
                np.copyto(out, raw)
                return True
            if action == BypassAction.RESUME:
                self.__m_dc_filter.m_reset()
                self.__m_dc_switch.m_start_warmup(0)
            self.__m_dc_filter.m_process_into(raw, out)
            blended = self.__m_dc_switch.m_finish_block(raw, out)
            if blended is not out:
                np.copyto(out, blended)
            return True
        except Exception as exc:
            raise RuntimeError(f"DC blocker failed: {exc}") from exc
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Scrub NaN/Inf, apply 5 Hz DC blocker, multiply by smoothed signed gain ramp."""
        try:
            block_length = int(audio_buffer.shape[0])
            if block_length <= 0:
                return audio_buffer
            self.__m_scratch = ScratchBuffer.s_Ensure(self.__m_scratch, block_length)
            self.m_out_buf = ScratchBuffer.s_Ensure(self.m_out_buf, block_length)
            SampleSanitizer.s_SanitizeInto(audio_buffer, self.__m_scratch)
            self.__m_block_dc(block_length)
            if not self.m_gain.m_process_inplace(self.m_out_buf, block_length):
                raise RuntimeError("GainStage.m_process_inplace reported failure")

            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.TRIM_DB, self.m_gain.m_get_gain_db()
            )
            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.DC_BLOCK, self.__m_dc_block
            )
            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.PHASE_INVERT, self.m_gain.m_get_invert()
            )
            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.GAIN_SMOOTH_MS, self.m_gain.m_get_smooth_ms()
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
            return self.m_out_buf[:block_length]
        except Exception as exc:
            raise RuntimeError(f"MicInputNode processing failed: {exc}") from exc
        finally:
            pass
