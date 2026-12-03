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
        self._safety_limiter.set_ceiling_db(LimiterConstants.DEFAULT_CEILING_DB)
        self._safety_limiter.set_release_ms(LimiterConstants.DEFAULT_RELEASE_MS)
        self._safety_limiter.set_lookahead_ms(LimiterConstants.DEFAULT_LOOKAHEAD_MS)
        self._safety_limiter.set_hold_ms(LimiterConstants.DEFAULT_HOLD_MS)
        self._safety_limiter.set_true_peak(LimiterConstants.DEFAULT_TRUE_PEAK)
        self._safety_limiter.set_auto_release(LimiterConstants.DEFAULT_AUTO_RELEASE)
        self._parameters = {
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
        self._out_buf = ScratchBuffer.ensure(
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
        self._safety_limiter.set_release_ms(rel)
        self._safety_limiter.set_lookahead_ms(la)
        self._safety_limiter.set_hold_ms(hold)
        self._parameters[LimiterParamKeys.RELEASE] = rel
        self._parameters[LimiterParamKeys.LOOKAHEAD] = la
        self._parameters[LimiterParamKeys.HOLD_MS] = hold
        return True

    def get_latency_samples(self) -> int:
        """Return exact integer audio delay alignment in samples."""
        return self._safety_limiter.get_latency_samples()

    def set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Reconfigure SafetyLimiter for updated sample rate."""
        res = super().set_sample_rate(sample_rate)
        if res.is_err():
            return res
        self._safety_limiter.configure(self._sample_rate)
        return res

    def apply_parameter_batch(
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
            return super().apply_parameter_batch(params, enabled=enabled, mode=mode)
        parsed_mode = LimiterReactionMode.try_from_str(params[LimiterParamKeys.REACTION_MODE])
        if parsed_mode is None:
            return ServiceResult.err(
                LimiterConstants.MSG_INVALID_REACTION_MODE,
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )
        validation = self.validate_parameter_batch(params)
        if validation.is_err():
            return validation
        forwarded = params
        if parsed_mode != self._reaction_mode:
            if self._is_timing_echo(params):
                forwarded = {
                    k: v for k, v in params.items() if k not in LimiterParamKeys.TIMING_KEYS
                }
            self._apply_reaction_mode_defaults(parsed_mode)
            self._reaction_mode = parsed_mode
        return super().apply_parameter_batch(forwarded, enabled=enabled, mode=mode)

    def _is_timing_echo(self, params: dict[str, object]) -> bool:
        """True when params carry timing keys and every one equals the node's current value."""
        present = [k for k in LimiterParamKeys.TIMING_KEYS if k in params]
        if not present:
            return False
        for key in present:
            raw = params[key]
            if isinstance(raw, bool) or not isinstance(raw, (int, float)):
                return False
            if float(raw) != self._parameters[key]:
                return False
        return True

    def validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free validation mirroring set_parameter (same validators and messages)."""
        checked: ServiceResult[float] | ServiceResult[bool] | None = None
        if param_name == LimiterParamKeys.CEILING:
            checked = SafetyLimiter.parse_ceiling_db(value)
        elif param_name == LimiterParamKeys.RELEASE:
            checked = SafetyLimiter.parse_release_ms(value)
        elif param_name == LimiterParamKeys.LOOKAHEAD:
            checked = SafetyLimiter.parse_lookahead_ms(value)
        elif param_name == LimiterParamKeys.HOLD_MS:
            checked = SafetyLimiter.parse_hold_ms(value)
        elif param_name in (LimiterParamKeys.TRUE_PEAK, LimiterParamKeys.AUTO_RELEASE):
            checked = DspValueValidator.parse_bool(value, LimiterConstants.MSG_INVALID_BOOL)
        elif (
            param_name == LimiterParamKeys.REACTION_MODE
            and LimiterReactionMode.try_from_str(value) is None
        ):
            return ServiceResult.err(
                LimiterConstants.MSG_INVALID_REACTION_MODE,
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )
        if checked is not None and (checked.is_err() or checked.get_data() is None):
            return ServiceResult.err(checked.get_message(), code=checked.get_code(), data=False)
        return super().validate_parameter(param_name, value)

    def set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate and forward limiter parameter to SafetyLimiter."""
        if param_name == LimiterParamKeys.CEILING:
            res = self._safety_limiter.set_ceiling_db(value)
            val = res.get_data()
            if res.is_err() or val is None:
                return ServiceResult.err(res.get_message(), code=res.get_code(), data=False)
            return super().set_parameter(LimiterParamKeys.CEILING, val)

        if param_name == LimiterParamKeys.RELEASE:
            res = self._safety_limiter.set_release_ms(value)
            val = res.get_data()
            if res.is_err() or val is None:
                return ServiceResult.err(res.get_message(), code=res.get_code(), data=False)
            return super().set_parameter(LimiterParamKeys.RELEASE, val)

        if param_name == LimiterParamKeys.LOOKAHEAD:
            res = self._safety_limiter.set_lookahead_ms(value)
            val = res.get_data()
            if res.is_err() or val is None:
                return ServiceResult.err(res.get_message(), code=res.get_code(), data=False)
            return super().set_parameter(LimiterParamKeys.LOOKAHEAD, val)

        if param_name == LimiterParamKeys.HOLD_MS:
            res = self._safety_limiter.set_hold_ms(value)
            val = res.get_data()
            if res.is_err() or val is None:
                return ServiceResult.err(res.get_message(), code=res.get_code(), data=False)
            return super().set_parameter(LimiterParamKeys.HOLD_MS, val)

        if param_name == LimiterParamKeys.REACTION_MODE:
            parsed_mode = LimiterReactionMode.try_from_str(value)
            if parsed_mode is None:
                return ServiceResult.err(
                    LimiterConstants.MSG_INVALID_REACTION_MODE,
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            if parsed_mode != self._reaction_mode:
                self._apply_reaction_mode_defaults(parsed_mode)
                self._reaction_mode = parsed_mode
            return super().set_parameter(LimiterParamKeys.REACTION_MODE, parsed_mode.value)

        if param_name == LimiterParamKeys.TRUE_PEAK:
            parsed_tp = DspValueValidator.parse_bool(value, LimiterConstants.MSG_INVALID_BOOL)
            flag_tp = parsed_tp.get_data()
            if parsed_tp.is_err() or flag_tp is None:
                return ServiceResult.err(
                    parsed_tp.get_message(), code=parsed_tp.get_code(), data=False
                )
            self._safety_limiter.set_true_peak(flag_tp)
            return super().set_parameter(LimiterParamKeys.TRUE_PEAK, flag_tp)

        if param_name == LimiterParamKeys.AUTO_RELEASE:
            parsed_ar = DspValueValidator.parse_bool(value, LimiterConstants.MSG_INVALID_BOOL)
            flag_ar = parsed_ar.get_data()
            if parsed_ar.is_err() or flag_ar is None:
                return ServiceResult.err(
                    parsed_ar.get_message(), code=parsed_ar.get_code(), data=False
                )
            self._safety_limiter.set_auto_release(flag_ar)
            return super().set_parameter(LimiterParamKeys.AUTO_RELEASE, flag_ar)

        return super().set_parameter(param_name, value)

    def clear_parameters(self) -> bool:
        """Restore calibrated default parameters and reset SafetyLimiter before hydration."""
        res = super().clear_parameters()
        self._init_default_parameters()
        self.reset()
        return res

    def reset(self) -> bool:
        """Reset SafetyLimiter delay, detector, smoother, and telemetry states."""
        super().reset()
        return self._safety_limiter.reset()

    def create_audition_clone(self) -> AudioNode:
        """Create an isolated shadow copy sharing configuration via _clone_by_construction."""
        return self._clone_by_construction()

    def _fault_fallback(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Fail-safe, not fail-open: a faulted limiter must never pass unprotected peaks.

        Returns a finite copy hard-clamped to digital full scale (no lookahead, no gain smoothing).
        """
        safe = np.empty_like(audio_buffer)
        DspUnitConverter.sanitize_into(audio_buffer, safe)
        np.clip(
            safe,
            -LevelStageConstants.SAFETY_LIMIT,
            LevelStageConstants.SAFETY_LIMIT,
            out=safe,
        )
        return safe

    def _process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        n = int(audio_buffer.shape[0])
        if n == 0:
            return audio_buffer
        self._ensure_scratch(n)
        out_view = self._out_buf[:n]
        DspUnitConverter.sanitize_into(audio_buffer, out_view)
        self._safety_limiter.process_inplace(out_view, n)

        headroom = HeadroomMeter.headroom_db(out_view, n)
        self._telemetry.set_custom_metric(
            LimiterTelemetryKeys.GAIN_REDUCTION_DB,
            round(self._safety_limiter.get_last_gain_reduction_db(), 2),
        )
        self._telemetry.set_custom_metric(
            LimiterTelemetryKeys.IS_LIMITING,
            self._safety_limiter.is_limiting(),
        )
        self._telemetry.set_custom_metric(
            LimiterTelemetryKeys.CEILING_DBFS,
            round(self._safety_limiter.get_ceiling_db(), 2),
        )
        self._telemetry.set_custom_metric(
            LimiterTelemetryKeys.INPUT_TRUE_PEAK_DBTP,
            round(self._safety_limiter.get_last_input_true_peak_dbtp(), 2),
        )
        self._telemetry.set_custom_metric(
            LimiterTelemetryKeys.OUTPUT_TRUE_PEAK_DBTP,
            round(self._safety_limiter.get_last_output_true_peak_dbtp(), 2),
        )
        self._telemetry.set_custom_metric(
            LimiterTelemetryKeys.HEADROOM_DB,
            round(headroom, 2),
        )
        self._telemetry.set_custom_metric(
            LimiterTelemetryKeys.LATENCY_SAMPLES,
            self._safety_limiter.get_latency_samples(),
        )
        self._telemetry.set_custom_metric(
            LimiterTelemetryKeys.REACTION_MODE,
            self._reaction_mode.value,
        )
        self._telemetry.set_custom_metric(
            LimiterTelemetryKeys.TRUE_PEAK,
            self._safety_limiter.get_true_peak(),
        )
        self._telemetry.set_custom_metric(
            LimiterTelemetryKeys.AUTO_RELEASE,
            self._safety_limiter.get_auto_release(),
        )
        return out_view
