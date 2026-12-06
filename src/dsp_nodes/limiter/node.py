"""Real-time Lookahead Brickwall True-Peak Limiter DSP node (Task 12-002).

Thin AudioNode wrapper composing SafetyLimiter and HeadroomMeter from src/dsp_output_controls/.
Grounded in:
- docs/dsp_research/compressor_and_limiter.md (§4, §7.4)
- docs/dsp_research/limiter_node_validation.md (§1-§3)
"""

import numpy as np

from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    NodeConfigMode,
    NodeIds,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp_math import DspUnitConverter, DspValueValidator, ScratchBuffer
from src.dsp_nodes.limiter.constants import LimiterConstants
from src.dsp_nodes.limiter.keys import LimiterParamKeys, LimiterTelemetryKeys
from src.dsp_nodes.limiter.modes import LimiterReactionMode
from src.dsp_output_controls import HeadroomMeter, LevelStageConstants, SafetyLimiter


class PeakLimiterNode(AudioNode):
    """Lookahead brickwall True-Peak limiter node delegating DSP to SafetyLimiter."""

    def __init__(
        self,
        node_id: str = NodeIds.LIMITER,
        name: str = LimiterConstants.DEFAULT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        super().__init__(
            node_id=node_id,
            name=name,
            sample_rate=sample_rate,
            implementation_status=implementation_status,
        )
        self._reaction_mode: LimiterReactionMode = LimiterReactionMode.FAST
        self._safety_limiter: SafetyLimiter = SafetyLimiter(
            sample_rate=sample_rate,
            ceiling_db=LimiterConstants.DEFAULT_CEILING_DB,
            release_ms=LimiterConstants.DEFAULT_RELEASE_MS,
            lookahead_ms=LimiterConstants.DEFAULT_LOOKAHEAD_MS,
            hold_ms=LimiterConstants.DEFAULT_HOLD_MS,
            true_peak=LimiterConstants.DEFAULT_TRUE_PEAK,
            auto_release=LimiterConstants.DEFAULT_AUTO_RELEASE,
        )
        self._out_buf: np.ndarray = np.zeros(
            LimiterConstants.INITIAL_SCRATCH_CAPACITY, dtype=np.float32
        )
        self._init_default_parameters()

    def _init_default_parameters(self) -> bool:
        self._reaction_mode = LimiterReactionMode.FAST
        self._safety_limiter.m_set_ceiling_db(LimiterConstants.DEFAULT_CEILING_DB)
        self._safety_limiter.m_set_release_ms(LimiterConstants.DEFAULT_RELEASE_MS)
        self._safety_limiter.m_set_lookahead_ms(LimiterConstants.DEFAULT_LOOKAHEAD_MS)
        self._safety_limiter.m_set_hold_ms(LimiterConstants.DEFAULT_HOLD_MS)
        self._safety_limiter.m_set_true_peak(LimiterConstants.DEFAULT_TRUE_PEAK)
        self._safety_limiter.m_set_auto_release(LimiterConstants.DEFAULT_AUTO_RELEASE)
        self.m_parameters = {
            LimiterParamKeys.CEILING: LimiterConstants.DEFAULT_CEILING_DB,
            LimiterParamKeys.RELEASE: LimiterConstants.DEFAULT_RELEASE_MS,
            LimiterParamKeys.LOOKAHEAD: LimiterConstants.DEFAULT_LOOKAHEAD_MS,
            LimiterParamKeys.HOLD_MS: LimiterConstants.DEFAULT_HOLD_MS,
            LimiterParamKeys.REACTION_MODE: self._reaction_mode.value,
            LimiterParamKeys.TRUE_PEAK: LimiterConstants.DEFAULT_TRUE_PEAK,
            LimiterParamKeys.AUTO_RELEASE: LimiterConstants.DEFAULT_AUTO_RELEASE,
        }
        return True

    def _ensure_scratch(self, n: int) -> bool:
        if n <= self._out_buf.shape[0]:
            return True
        self._out_buf = ScratchBuffer.s_Ensure(
            self._out_buf, max(n, LimiterConstants.INITIAL_SCRATCH_CAPACITY), fill=0.0
        )
        return True

    def _apply_reaction_mode_defaults(self, mode: LimiterReactionMode) -> bool:
        if mode == LimiterReactionMode.SMOOTH:
            rel = LimiterConstants.SMOOTH_RELEASE_MS
            la = LimiterConstants.SMOOTH_LOOKAHEAD_MS
            hold = LimiterConstants.SMOOTH_HOLD_MS
        else:
            rel = LimiterConstants.FAST_RELEASE_MS
            la = LimiterConstants.FAST_LOOKAHEAD_MS
            hold = LimiterConstants.FAST_HOLD_MS
        self._safety_limiter.m_set_release_ms(rel)
        self._safety_limiter.m_set_lookahead_ms(la)
        self._safety_limiter.m_set_hold_ms(hold)
        self.m_parameters[LimiterParamKeys.RELEASE] = rel
        self.m_parameters[LimiterParamKeys.LOOKAHEAD] = la
        self.m_parameters[LimiterParamKeys.HOLD_MS] = hold
        return True

    def get_latency_samples(self) -> int:
        """Return exact integer audio delay alignment in samples."""
        return self._safety_limiter.m_get_latency_samples()

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Reconfigure SafetyLimiter for updated sample rate."""
        res = super().m_set_sample_rate(sample_rate)
        if res.m_is_err():
            return res
        self._safety_limiter.m_configure(self.m_sample_rate)
        return res

    def m_apply_parameter_batch(
        self,
        params: dict[str, object],
        enabled: bool | None = None,
        mode: NodeConfigMode | None = None,
    ) -> ServiceResult[bool]:
        """Apply a batch treating reactionMode as a preset (precedence table: dossier §5).

        An invalid mode is rejected before any state changes. A mode that differs from the current
        one applies its timing defaults first; explicit timing keys then override them unless every
        explicit timing key merely echoes the node's previous value (a full-state GUI echo).
        """
        if LimiterParamKeys.REACTION_MODE not in params:
            return super().m_apply_parameter_batch(params, enabled=enabled, mode=mode)
        parsed_mode = LimiterReactionMode.try_from_str(params[LimiterParamKeys.REACTION_MODE])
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
        if parsed_mode != self._reaction_mode:
            if self._is_timing_echo(params):
                forwarded = {
                    k: v for k, v in params.items() if k not in LimiterParamKeys.TIMING_KEYS
                }
            self._apply_reaction_mode_defaults(parsed_mode)
            self._reaction_mode = parsed_mode
        return super().m_apply_parameter_batch(forwarded, enabled=enabled, mode=mode)

    def _is_timing_echo(self, params: dict[str, object]) -> bool:
        """True when params carry timing keys and every one equals the node's current value."""
        present = [k for k in LimiterParamKeys.TIMING_KEYS if k in params]
        if not present:
            return False
        for key in present:
            raw = params[key]
            if isinstance(raw, bool) or not isinstance(raw, (int, float)):
                return False
            if float(raw) != self.m_parameters[key]:
                return False
        return True

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free validation mirroring set_parameter (same validators and messages)."""
        checked: ServiceResult[float] | ServiceResult[bool] | None = None
        if param_name == LimiterParamKeys.CEILING:
            checked = SafetyLimiter.s_ParseCeilingDb(value)
        elif param_name == LimiterParamKeys.RELEASE:
            checked = SafetyLimiter.s_ParseReleaseMs(value)
        elif param_name == LimiterParamKeys.LOOKAHEAD:
            checked = SafetyLimiter.s_ParseLookaheadMs(value)
        elif param_name == LimiterParamKeys.HOLD_MS:
            checked = SafetyLimiter.s_ParseHoldMs(value)
        elif param_name in (LimiterParamKeys.TRUE_PEAK, LimiterParamKeys.AUTO_RELEASE):
            checked = DspValueValidator.s_ParseBool(value, LimiterConstants.MSG_INVALID_BOOL)
        elif (
            param_name == LimiterParamKeys.REACTION_MODE
            and LimiterReactionMode.try_from_str(value) is None
        ):
            return ServiceResult.s_Err(
                LimiterConstants.MSG_INVALID_REACTION_MODE,
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )
        if checked is not None and (checked.m_is_err() or checked.m_get_data() is None):
            return ServiceResult.s_Err(
                checked.m_get_message(), code=checked.m_get_code(), data=False
            )
        return super().m_validate_parameter(param_name, value)

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate and forward limiter parameter to SafetyLimiter."""
        if param_name == LimiterParamKeys.CEILING:
            res = self._safety_limiter.m_set_ceiling_db(value)
            val = res.m_get_data()
            if res.m_is_err() or val is None:
                return ServiceResult.s_Err(res.m_get_message(), code=res.m_get_code(), data=False)
            return super().m_set_parameter(LimiterParamKeys.CEILING, val)

        if param_name == LimiterParamKeys.RELEASE:
            res = self._safety_limiter.m_set_release_ms(value)
            val = res.m_get_data()
            if res.m_is_err() or val is None:
                return ServiceResult.s_Err(res.m_get_message(), code=res.m_get_code(), data=False)
            return super().m_set_parameter(LimiterParamKeys.RELEASE, val)

        if param_name == LimiterParamKeys.LOOKAHEAD:
            res = self._safety_limiter.m_set_lookahead_ms(value)
            val = res.m_get_data()
            if res.m_is_err() or val is None:
                return ServiceResult.s_Err(res.m_get_message(), code=res.m_get_code(), data=False)
            return super().m_set_parameter(LimiterParamKeys.LOOKAHEAD, val)

        if param_name == LimiterParamKeys.HOLD_MS:
            res = self._safety_limiter.m_set_hold_ms(value)
            val = res.m_get_data()
            if res.m_is_err() or val is None:
                return ServiceResult.s_Err(res.m_get_message(), code=res.m_get_code(), data=False)
            return super().m_set_parameter(LimiterParamKeys.HOLD_MS, val)

        if param_name == LimiterParamKeys.REACTION_MODE:
            parsed_mode = LimiterReactionMode.try_from_str(value)
            if parsed_mode is None:
                return ServiceResult.s_Err(
                    LimiterConstants.MSG_INVALID_REACTION_MODE,
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            if parsed_mode != self._reaction_mode:
                self._apply_reaction_mode_defaults(parsed_mode)
                self._reaction_mode = parsed_mode
            return super().m_set_parameter(LimiterParamKeys.REACTION_MODE, parsed_mode.value)

        if param_name == LimiterParamKeys.TRUE_PEAK:
            parsed_tp = DspValueValidator.s_ParseBool(value, LimiterConstants.MSG_INVALID_BOOL)
            flag_tp = parsed_tp.m_get_data()
            if parsed_tp.m_is_err() or flag_tp is None:
                return ServiceResult.s_Err(
                    parsed_tp.m_get_message(), code=parsed_tp.m_get_code(), data=False
                )
            self._safety_limiter.m_set_true_peak(flag_tp)
            return super().m_set_parameter(LimiterParamKeys.TRUE_PEAK, flag_tp)

        if param_name == LimiterParamKeys.AUTO_RELEASE:
            parsed_ar = DspValueValidator.s_ParseBool(value, LimiterConstants.MSG_INVALID_BOOL)
            flag_ar = parsed_ar.m_get_data()
            if parsed_ar.m_is_err() or flag_ar is None:
                return ServiceResult.s_Err(
                    parsed_ar.m_get_message(), code=parsed_ar.m_get_code(), data=False
                )
            self._safety_limiter.m_set_auto_release(flag_ar)
            return super().m_set_parameter(LimiterParamKeys.AUTO_RELEASE, flag_ar)

        return super().m_set_parameter(param_name, value)

    def m_clear_parameters(self) -> bool:
        """Restore calibrated default parameters and reset SafetyLimiter before hydration."""
        res = super().m_clear_parameters()
        self._init_default_parameters()
        self.m_reset()
        return res

    def m_reset(self) -> bool:
        """Reset SafetyLimiter delay, detector, smoother, and telemetry states."""
        super().m_reset()
        return self._safety_limiter.m_reset()

    def m_create_audition_clone(self) -> AudioNode:
        """Create an isolated shadow copy sharing configuration via _clone_by_construction."""
        return self.m_clone_by_construction()

    def m_fault_fallback(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Fail-safe, not fail-open: a faulted limiter must never pass unprotected peaks.

        Returns a finite copy hard-clamped to digital full scale (no lookahead, no gain smoothing).
        """
        safe = np.empty_like(audio_buffer)
        DspUnitConverter.s_SanitizeInto(audio_buffer, safe)
        np.clip(
            safe,
            -LevelStageConstants.SAFETY_LIMIT,
            LevelStageConstants.SAFETY_LIMIT,
            out=safe,
        )
        return safe

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        n = int(audio_buffer.shape[0])
        if n == 0:
            return audio_buffer
        self._ensure_scratch(n)
        out_view = self._out_buf[:n]
        DspUnitConverter.s_SanitizeInto(audio_buffer, out_view)
        self._safety_limiter.m_process_inplace(out_view, n)

        headroom = HeadroomMeter.s_HeadroomDb(out_view, n)
        self.m_telemetry.m_set_custom_metric(
            LimiterTelemetryKeys.GAIN_REDUCTION_DB,
            round(self._safety_limiter.m_get_last_gain_reduction_db(), 2),
        )
        self.m_telemetry.m_set_custom_metric(
            LimiterTelemetryKeys.IS_LIMITING,
            self._safety_limiter.m_is_limiting(),
        )
        self.m_telemetry.m_set_custom_metric(
            LimiterTelemetryKeys.CEILING_DBFS,
            round(self._safety_limiter.m_get_ceiling_db(), 2),
        )
        self.m_telemetry.m_set_custom_metric(
            LimiterTelemetryKeys.INPUT_TRUE_PEAK_DBTP,
            round(self._safety_limiter.m_get_last_input_true_peak_dbtp(), 2),
        )
        self.m_telemetry.m_set_custom_metric(
            LimiterTelemetryKeys.OUTPUT_TRUE_PEAK_DBTP,
            round(self._safety_limiter.m_get_last_output_true_peak_dbtp(), 2),
        )
        self.m_telemetry.m_set_custom_metric(
            LimiterTelemetryKeys.HEADROOM_DB,
            round(headroom, 2),
        )
        self.m_telemetry.m_set_custom_metric(
            LimiterTelemetryKeys.LATENCY_SAMPLES,
            self._safety_limiter.m_get_latency_samples(),
        )
        self.m_telemetry.m_set_custom_metric(
            LimiterTelemetryKeys.REACTION_MODE,
            self._reaction_mode.value,
        )
        self.m_telemetry.m_set_custom_metric(
            LimiterTelemetryKeys.TRUE_PEAK,
            self._safety_limiter.m_get_true_peak(),
        )
        self.m_telemetry.m_set_custom_metric(
            LimiterTelemetryKeys.AUTO_RELEASE,
            self._safety_limiter.m_get_auto_release(),
        )
        return out_view
