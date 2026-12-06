"""Mic Input conditioning node (5 Hz DC blocker, smoothed trim, polarity invert)."""

import numpy as np

from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    NodeIds,
    NodeImplementationStatus,
    ServiceResult,
)
from src.dsp_math import (
    DcBlockerFilter,
    DspConstants,
    DspUnitConverter,
    DspValueValidator,
    ScratchBuffer,
)
from src.dsp_nodes.io_common import (
    IoNodeConstants,
    IoNodeParamKeys,
    IoNodeTelemetryKeys,
)
from src.dsp_output_controls import GainStage, GainStageConfig


class MicInputNode(AudioNode):
    """Pre-chain vocal conditioning: 5 Hz DC blocker, smoothed +-24 dB trim, and 180 deg invert."""

    def __init__(
        self,
        node_id: str = NodeIds.INPUT,
        name: str = "Mic Input",
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        super().__init__(
            node_id=node_id,
            name=name,
            sample_rate=sample_rate,
            implementation_status=implementation_status,
        )
        self._dc_block: bool = True
        self._dc_filter: DcBlockerFilter = DcBlockerFilter(
            sample_rate=sample_rate,
            cutoff_hz=IoNodeConstants.DC_CUTOFF_HZ,
        )
        self._gain: GainStage = GainStage(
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
        self._scratch: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._out_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._init_default_parameters()

    def _init_default_parameters(self) -> bool:
        """Populate canonical default dictionary values."""
        self._dc_block = True
        self._dc_filter.m_configure(
            sample_rate=self.m_sample_rate, cutoff_hz=IoNodeConstants.DC_CUTOFF_HZ
        )
        self._gain.m_restore_defaults()
        self.m_parameters[IoNodeParamKeys.DEV] = IoNodeConstants.DEFAULT_INPUT_DEV
        self.m_parameters[IoNodeParamKeys.TRIM] = self._gain.m_get_gain_db()
        self.m_parameters[IoNodeParamKeys.DC_BLOCK] = self._dc_block
        self.m_parameters[IoNodeParamKeys.PHASE_INVERT] = self._gain.m_get_invert()
        self.m_parameters[IoNodeParamKeys.GAIN_SMOOTH_MS] = self._gain.m_get_smooth_ms()
        return True

    def _ensure_scratch_capacity(self, block_len: int) -> bool:
        """Grow pre-allocated scratch buffers only when block size exceeds capacity."""
        self._scratch = ScratchBuffer.s_Ensure(self._scratch, block_len)
        self._out_buf = ScratchBuffer.s_Ensure(self._out_buf, block_len)
        return True

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Reconfigure DC blocker and smoother coefficients on sample rate change."""
        res = super().m_set_sample_rate(sample_rate)
        if res.m_is_ok():
            self._dc_filter.m_configure(
                sample_rate=self.m_sample_rate,
                cutoff_hz=IoNodeConstants.DC_CUTOFF_HZ,
            )
            self._gain.m_configure(self.m_sample_rate)
        return res

    def m_clear_parameters(self) -> bool:
        """Reset cached conditioning fields and parameter map back to defaults before hydration."""
        res = super().m_clear_parameters()
        self._dc_block = True
        self._gain.m_restore_defaults()
        self._dc_filter.m_reset()
        return res

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate and apply trim, dcBlock, phaseInvert, gainSmoothMs, or device label."""
        if param_name in IoNodeParamKeys.INPUT_GAIN_ALIASES:
            gain_res = self._gain.m_set_gain_db(value)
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
            parsed_b = DspValueValidator.s_ParseBool(value, IoNodeConstants.MSG_INVALID_BOOL)
            flag = parsed_b.m_get_data()
            if parsed_b.m_is_err() or flag is None:
                return ServiceResult.s_Err(
                    parsed_b.m_get_message(), code=parsed_b.m_get_code(), data=False
                )
            self._dc_block = flag
            return super().m_set_parameter(param_name, flag)

        if param_name == IoNodeParamKeys.PHASE_INVERT:
            parsed_p = DspValueValidator.s_ParseBool(value, IoNodeConstants.MSG_INVALID_BOOL)
            inv = parsed_p.m_get_data()
            if parsed_p.m_is_err() or inv is None:
                return ServiceResult.s_Err(
                    parsed_p.m_get_message(), code=parsed_p.m_get_code(), data=False
                )
            self._gain.m_set_invert(inv)
            return super().m_set_parameter(param_name, inv)

        if param_name == IoNodeParamKeys.GAIN_SMOOTH_MS:
            smooth_res = self._gain.m_set_smooth_ms(value)
            ms_val = smooth_res.m_get_data()
            if smooth_res.m_is_err() or ms_val is None:
                return ServiceResult.s_Err(
                    smooth_res.m_get_message(), code=smooth_res.m_get_code(), data=False
                )
            return super().m_set_parameter(param_name, ms_val)

        return super().m_set_parameter(param_name, value)

    def m_reset(self) -> bool:
        """Reset DC blocker state and snap gain smoother cleanly to target."""
        self._dc_filter.m_reset()
        self._gain.m_reset()
        return True

    def m_create_audition_clone(self) -> AudioNode:
        """Create an isolated stateful clone for AuditionShadowPool."""
        return self.m_clone_by_construction()

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Scrub NaN/Inf, apply 5 Hz DC blocker, multiply by smoothed signed gain ramp."""
        n = int(audio_buffer.shape[0])
        if n <= 0:
            return audio_buffer
        self._ensure_scratch_capacity(n)
        DspUnitConverter.s_SanitizeInto(audio_buffer, self._scratch)
        if self._dc_block:
            self._dc_filter.m_process_into(self._scratch[:n], self._out_buf)
        else:
            np.copyto(self._out_buf[:n], self._scratch[:n], casting="unsafe")

        self._gain.m_process_inplace(self._out_buf, n)

        self.m_telemetry.m_set_custom_metric(
            IoNodeTelemetryKeys.TRIM_DB, self._gain.m_get_gain_db()
        )
        self.m_telemetry.m_set_custom_metric(IoNodeTelemetryKeys.DC_BLOCK, self._dc_block)
        self.m_telemetry.m_set_custom_metric(
            IoNodeTelemetryKeys.PHASE_INVERT, self._gain.m_get_invert()
        )
        self.m_telemetry.m_set_custom_metric(
            IoNodeTelemetryKeys.GAIN_SMOOTH_MS, self._gain.m_get_smooth_ms()
        )
        self.m_telemetry.m_set_custom_metric(
            IoNodeTelemetryKeys.DC_OFFSET_EST,
            round(self._dc_filter.m_get_dc_estimate(), 6) if self._dc_block else DspConstants.ZERO,
        )
        return self._out_buf[:n]
