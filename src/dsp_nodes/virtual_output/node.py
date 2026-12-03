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
    """Post-chain master gain (+-24 dB) with smoothed outputCap [-36..0 dBFS] & hard [-1, +1] guard.
    """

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
        self._gain.restore_defaults()
        self._cap.restore_defaults()
        self._parameters[IoNodeParamKeys.DEST] = IoNodeConstants.DEFAULT_OUTPUT_DEST
        self._parameters[IoNodeParamKeys.GAIN] = self._gain.get_gain_db()
        self._parameters[IoNodeParamKeys.OUTPUT_CAP] = self._cap.get_cap_db()
        self._parameters[IoNodeParamKeys.GAIN_SMOOTH_MS] = self._gain.get_smooth_ms()
        return True

    def _ensure_scratch_capacity(self, block_len: int) -> bool:
        """Grow pre-allocated buffers only when block length increases."""
        self._out_buf = ScratchBuffer.ensure(self._out_buf, block_len)
        return True

    def get_clipped_samples(self) -> int:
        """Return cumulative sample count clipped at +-1.0 hardware boundary."""
        return self._cap.get_total_clipped()

    def set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Reconfigure gain and ceiling smoothers on sample rate change."""
        res = super().set_sample_rate(sample_rate)
        if res.is_ok():
            self._gain.configure(self._sample_rate)
            self._cap.configure(self._sample_rate)
        return res

    def clear_parameters(self) -> bool:
        """Restore factory defaults cleanly prior to hydration or rollback."""
        res = super().clear_parameters()
        self._gain.restore_defaults()
        self._cap.restore_defaults()
        return res

    def set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate and apply master gain, outputCap ceiling, gainSmoothMs, or dest."""
        if param_name in IoNodeParamKeys.OUTPUT_GAIN_ALIASES:
            gain_res = self._gain.set_gain_db(value)
            numeric = gain_res.get_data()
            if gain_res.is_err() or numeric is None:
                return ServiceResult.err(
                    gain_res.get_message(), code=gain_res.get_code(), data=False
                )
            for alias in IoNodeParamKeys.OUTPUT_GAIN_ALIASES:
                if alias != IoNodeParamKeys.GAIN:
                    self._parameters.pop(alias, None)
            return super().set_parameter(IoNodeParamKeys.GAIN, numeric)

        if param_name == IoNodeParamKeys.OUTPUT_CAP:
            cap_res = self._cap.set_cap_db(value)
            cap_db = cap_res.get_data()
            if cap_res.is_err() or cap_db is None:
                return ServiceResult.err(cap_res.get_message(), code=cap_res.get_code(), data=False)
            return super().set_parameter(param_name, cap_db)

        if param_name == IoNodeParamKeys.GAIN_SMOOTH_MS:
            smooth_res = self._gain.set_smooth_ms(value)
            ms_val = smooth_res.get_data()
            if smooth_res.is_err() or ms_val is None:
                return ServiceResult.err(
                    smooth_res.get_message(), code=smooth_res.get_code(), data=False
                )
            self._cap.set_smooth_ms(ms_val)
            return super().set_parameter(param_name, ms_val)

        return super().set_parameter(param_name, value)

    def reset(self) -> bool:
        """Reset clip counter and snap smoothers cleanly."""
        self._gain.reset()
        self._cap.reset()
        return True

    def create_audition_clone(self) -> AudioNode:
        """Create an independent clone for AuditionShadowPool."""
        return self._clone_by_construction()

    def _process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Apply smoothed master gain, enforce outputCap & +-1.0 guard, emit telemetry."""
        n = int(audio_buffer.shape[0])
        if n <= 0:
            return audio_buffer
        self._ensure_scratch_capacity(n)
        DspUnitConverter.sanitize_into(audio_buffer, self._out_buf)
        self._gain.process_inplace(self._out_buf, n)
        self._cap.process_inplace(self._out_buf, n)

        headroom_db = HeadroomMeter.headroom_db(self._out_buf, n)
        self._telemetry.set_custom_metric(IoNodeTelemetryKeys.GAIN_DB, self._gain.get_gain_db())
        self._telemetry.set_custom_metric(
            IoNodeTelemetryKeys.OUTPUT_CAP_DBFS, self._cap.get_cap_db()
        )
        self._telemetry.set_custom_metric(
            IoNodeTelemetryKeys.GAIN_SMOOTH_MS, self._gain.get_smooth_ms()
        )
        self._telemetry.set_custom_metric(
            IoNodeTelemetryKeys.CLIPPED_SAMPLES,
            float(self._cap.get_total_clipped()),
        )
        self._telemetry.set_custom_metric(
            IoNodeTelemetryKeys.IS_CLIPPING, self._cap.get_last_clip_hits() > 0
        )
        self._telemetry.set_custom_metric(
            IoNodeTelemetryKeys.CAP_ENGAGED, self._cap.get_last_cap_hits() > 0
        )
        self._telemetry.set_custom_metric(IoNodeTelemetryKeys.HEADROOM_DB, round(headroom_db, 2))
        return self._out_buf[:n]
