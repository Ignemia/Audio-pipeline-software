"""Virtual Output node (smoothed gain, ceiling cap, clip counting, headroom)."""

import numpy as np

from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    NodeIds,
    NodeImplementationStatus,
    ServiceResult,
)
from src.dsp_math import (
    DspUnitConverter,
    ScratchBuffer,
)
from src.dsp_nodes.io_common import (
    IoNodeConstants,
    IoNodeParamKeys,
    IoNodeTelemetryKeys,
)
from src.dsp_output_controls import CeilingCap, GainStage, GainStageConfig, HeadroomMeter


class VirtualOutputNode(AudioNode):
    """Post-chain master gain (+-24 dB) with smoothed outputCap and hard [-1, +1] guard."""

    def __init__(
        self,
        node_id: str = NodeIds.OUTPUT,
        name: str = "Virtual Output",
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        super().__init__(
            node_id=node_id,
            name=name,
            sample_rate=sample_rate,
            implementation_status=implementation_status,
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
        self._cap: CeilingCap = CeilingCap(
            sample_rate,
            IoNodeConstants.DEFAULT_SMOOTH_MS,
            IoNodeConstants.MSG_INVALID_CAP,
        )
        self._out_buf: np.ndarray = np.zeros(
            IoNodeConstants.INITIAL_SCRATCH_CAPACITY, dtype=np.float32
        )
        self._init_default_parameters()

    def _init_default_parameters(self) -> bool:
        """Initialize canonical master output parameters."""
        self._gain.m_restore_defaults()
        self._cap.m_restore_defaults()
        self.m_parameters[IoNodeParamKeys.DEST] = IoNodeConstants.DEFAULT_OUTPUT_DEST
        self.m_parameters[IoNodeParamKeys.GAIN] = self._gain.m_get_gain_db()
        self.m_parameters[IoNodeParamKeys.OUTPUT_CAP] = self._cap.m_get_cap_db()
        self.m_parameters[IoNodeParamKeys.GAIN_SMOOTH_MS] = self._gain.m_get_smooth_ms()
        return True

    def _ensure_scratch_capacity(self, block_len: int) -> bool:
        """Grow pre-allocated buffers only when block length increases."""
        self._out_buf = ScratchBuffer.s_Ensure(self._out_buf, block_len)
        return True

    def get_clipped_samples(self) -> int:
        """Return cumulative sample count clipped at +-1.0 hardware boundary."""
        return self._cap.m_get_total_clipped()

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Reconfigure gain and ceiling smoothers on sample rate change."""
        res = super().m_set_sample_rate(sample_rate)
        if res.m_is_ok():
            self._gain.m_configure(self.m_sample_rate)
            self._cap.m_configure(self.m_sample_rate)
        return res

    def m_clear_parameters(self) -> bool:
        """Restore factory defaults cleanly prior to hydration or rollback."""
        res = super().m_clear_parameters()
        self._gain.m_restore_defaults()
        self._cap.m_restore_defaults()
        return res

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate and apply master gain, outputCap ceiling, gainSmoothMs, or dest."""
        if param_name in IoNodeParamKeys.OUTPUT_GAIN_ALIASES:
            gain_res = self._gain.m_set_gain_db(value)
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
            cap_res = self._cap.m_set_cap_db(value)
            cap_db = cap_res.m_get_data()
            if cap_res.m_is_err() or cap_db is None:
                return ServiceResult.s_Err(
                    cap_res.m_get_message(), code=cap_res.m_get_code(), data=False
                )
            return super().m_set_parameter(param_name, cap_db)

        if param_name == IoNodeParamKeys.GAIN_SMOOTH_MS:
            smooth_res = self._gain.m_set_smooth_ms(value)
            ms_val = smooth_res.m_get_data()
            if smooth_res.m_is_err() or ms_val is None:
                return ServiceResult.s_Err(
                    smooth_res.m_get_message(), code=smooth_res.m_get_code(), data=False
                )
            self._cap.m_set_smooth_ms(ms_val)
            return super().m_set_parameter(param_name, ms_val)

        return super().m_set_parameter(param_name, value)

    def m_reset(self) -> bool:
        """Reset clip counter and snap smoothers cleanly."""
        self._gain.m_reset()
        self._cap.m_reset()
        return True

    def m_create_audition_clone(self) -> AudioNode:
        """Create an independent clone for AuditionShadowPool."""
        return self.m_clone_by_construction()

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Apply smoothed master gain, enforce outputCap & +-1.0 guard, emit telemetry."""
        n = int(audio_buffer.shape[0])
        if n <= 0:
            return audio_buffer
        self._ensure_scratch_capacity(n)
        DspUnitConverter.s_SanitizeInto(audio_buffer, self._out_buf)
        self._gain.m_process_inplace(self._out_buf, n)
        self._cap.m_process_inplace(self._out_buf, n)

        headroom_db = HeadroomMeter.s_HeadroomDb(self._out_buf, n)
        self.m_telemetry.m_set_custom_metric(
            IoNodeTelemetryKeys.GAIN_DB, self._gain.m_get_gain_db()
        )
        self.m_telemetry.m_set_custom_metric(
            IoNodeTelemetryKeys.OUTPUT_CAP_DBFS, self._cap.m_get_cap_db()
        )
        self.m_telemetry.m_set_custom_metric(
            IoNodeTelemetryKeys.GAIN_SMOOTH_MS, self._gain.m_get_smooth_ms()
        )
        self.m_telemetry.m_set_custom_metric(
            IoNodeTelemetryKeys.CLIPPED_SAMPLES,
            float(self._cap.m_get_total_clipped()),
        )
        self.m_telemetry.m_set_custom_metric(
            IoNodeTelemetryKeys.IS_CLIPPING, self._cap.m_get_last_clip_hits() > 0
        )
        self.m_telemetry.m_set_custom_metric(
            IoNodeTelemetryKeys.CAP_ENGAGED, self._cap.m_get_last_cap_hits() > 0
        )
        self.m_telemetry.m_set_custom_metric(IoNodeTelemetryKeys.HEADROOM_DB, round(headroom_db, 2))
        return self._out_buf[:n]
