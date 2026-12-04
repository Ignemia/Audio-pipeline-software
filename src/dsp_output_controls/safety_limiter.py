"""Zero-overshoot 4-stage lookahead True-Peak brickwall SafetyLimiter.

References:
- [DP-1] ITU-R Recommendation BS.1770-4 / BS.1770-5 True-Peak Measurement
- [DP-4] G. Luff / Signalsmith Audio (2022), Designing a Straightforward Limiter
- ``docs/dsp_research/dynamics_primitives.md`` & ``compressor_and_limiter.md``
- ``docs/dsp_research/limiter_node_validation.md`` section 4.3 (live geometry fade, ``KD-005``)
"""

import numpy as np

from src.dsp_core import DspBaseConstants, ServiceResult
from src.dsp_math import (
    CascadedBoxSmoother,
    CircularDelayLine,
    DspConstants,
    DspPrimitiveConstants,
    DspUnitConverter,
    DspValueValidator,
    ParameterSmoother,
    ScratchBuffer,
    SlidingWindowMin,
    TruePeakOversampler,
)
from src.dsp_output_controls.constants import LevelStageConstants
from src.dsp_output_controls.geometry_fade import GeometryFadeSequencer
from src.dsp_output_controls.geometry_fade_phase import GeometryFadePhase
from src.dsp_output_controls.level_stage import ILevelStage


class SafetyLimiter(ILevelStage):
    """Signalsmith 4-stage lookahead brickwall limiter with optional 4x True-Peak guard."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        ceiling_db: float = LevelStageConstants.LIMITER_DEFAULT_CEILING_DB,
        release_ms: float = LevelStageConstants.LIMITER_DEFAULT_RELEASE_MS,
        lookahead_ms: float = LevelStageConstants.LIMITER_DEFAULT_LOOKAHEAD_MS,
        hold_ms: float = LevelStageConstants.LIMITER_DEFAULT_HOLD_MS,
        true_peak: bool = True,
        auto_release: bool = True,
        smooth_ms: float = LevelStageConstants.LIMITER_DEFAULT_SMOOTH_MS,
        capacity: int = LevelStageConstants.INITIAL_RAMP_CAPACITY,
    ) -> None:
        self._sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE
        self._ceiling_db: float = LevelStageConstants.LIMITER_DEFAULT_CEILING_DB
        self._release_ms: float = LevelStageConstants.LIMITER_DEFAULT_RELEASE_MS
        self._lookahead_ms: float = LevelStageConstants.LIMITER_DEFAULT_LOOKAHEAD_MS
        self._hold_ms: float = LevelStageConstants.LIMITER_DEFAULT_HOLD_MS
        self._true_peak: bool = true_peak
        self._auto_release: bool = auto_release
        self._smooth_ms: float = max(DspConstants.ZERO, float(smooth_ms))
        self._capacity: int = max(1, capacity)
        self._has_processed: bool = False
        self._geometry_pending: bool = False
        self._active_true_peak: bool = true_peak
        self._span_samples: int = 0
        self._min_window_len: int = 1
        self._alpha_rel_fast: float = DspConstants.ZERO
        self._alpha_rel_slow: float = DspConstants.ZERO
        self._alpha_charge: float = DspConstants.ZERO
        self._rel_fast_db: float = DspConstants.ZERO
        self._rel_slow_db: float = DspConstants.ZERO
        self._last_gain_reduction_db: float = DspConstants.ZERO
        self._last_input_true_peak_dbtp: float = DspBaseConstants.SILENCE_DBFS
        self._last_output_true_peak_dbtp: float = DspBaseConstants.SILENCE_DBFS
        self._ceiling_smoother: ParameterSmoother = ParameterSmoother(
            initial_value=self._ceiling_db,
            sample_rate=self._sample_rate,
            smooth_ms=self._smooth_ms,
        )
        self._in_tp: TruePeakOversampler = TruePeakOversampler(capacity=self._capacity)
        self._out_tp: TruePeakOversampler = TruePeakOversampler(capacity=self._capacity)
        self._min_win: SlidingWindowMin = SlidingWindowMin(window_len=1, capacity=self._capacity)
        self._box_smooth: CascadedBoxSmoother = CascadedBoxSmoother(
            span_samples=0,
            initial_value=DspConstants.ZERO,
            capacity=self._capacity,
        )
        self._delay: CircularDelayLine = CircularDelayLine(
            max_delay_samples=LevelStageConstants.LIMITER_MAX_DELAY_SAMPLES
        )
        self._fade: GeometryFadeSequencer = GeometryFadeSequencer(
            sample_rate=self._sample_rate,
            fade_ms=LevelStageConstants.LIMITER_GEOMETRY_FADE_MS,
        )
        self._sanitized_buf: np.ndarray = np.zeros(self._capacity, dtype=np.float32)
        self._delayed_buf: np.ndarray = np.zeros(self._capacity, dtype=np.float32)
        self._peak_buf: np.ndarray = np.zeros(self._capacity, dtype=np.float64)
        self._out_peak_buf: np.ndarray = np.zeros(self._capacity, dtype=np.float64)
        self._peak_db_buf: np.ndarray = np.zeros(self._capacity, dtype=np.float64)
        self._ceil_db_buf: np.ndarray = np.zeros(self._capacity, dtype=np.float64)
        self._req_db_buf: np.ndarray = np.zeros(self._capacity, dtype=np.float64)
        self._min_db_buf: np.ndarray = np.zeros(self._capacity, dtype=np.float64)
        self._rel_db_buf: np.ndarray = np.zeros(self._capacity, dtype=np.float64)
        self._gain_db_buf: np.ndarray = np.zeros(self._capacity, dtype=np.float64)
        self._gain_lin_buf: np.ndarray = np.ones(self._capacity, dtype=np.float32)
        self.set_ceiling_db(ceiling_db)
        self.set_release_ms(release_ms)
        self.set_lookahead_ms(lookahead_ms)
        self.set_hold_ms(hold_ms)
        self.configure(sample_rate)

    def _ensure_scratch(self, n: int) -> bool:
        if n <= self._sanitized_buf.shape[0]:
            return True
        cap = max(n, self._capacity)
        self._sanitized_buf = ScratchBuffer.ensure(self._sanitized_buf, cap, fill=0.0)
        self._delayed_buf = ScratchBuffer.ensure(self._delayed_buf, cap, fill=0.0)
        self._peak_buf = ScratchBuffer.ensure(self._peak_buf, cap, fill=0.0)
        self._out_peak_buf = ScratchBuffer.ensure(self._out_peak_buf, cap, fill=0.0)
        self._peak_db_buf = ScratchBuffer.ensure(self._peak_db_buf, cap, fill=0.0)
        self._ceil_db_buf = ScratchBuffer.ensure(self._ceil_db_buf, cap, fill=0.0)
        self._req_db_buf = ScratchBuffer.ensure(self._req_db_buf, cap, fill=0.0)
        self._min_db_buf = ScratchBuffer.ensure(self._min_db_buf, cap, fill=0.0)
        self._rel_db_buf = ScratchBuffer.ensure(self._rel_db_buf, cap, fill=0.0)
        self._gain_db_buf = ScratchBuffer.ensure(self._gain_db_buf, cap, fill=0.0)
        self._gain_lin_buf = ScratchBuffer.ensure(self._gain_lin_buf, cap, fill=DspConstants.UNITY)
        return True

    def _update_release_coeffs(self) -> bool:
        sr = self._sample_rate
        self._alpha_rel_fast = DspUnitConverter.time_ms_to_coeff(self._release_ms, sr)
        slow_ms = max(
            LevelStageConstants.LIMITER_PDR_SLOW_MIN_MS,
            min(
                LevelStageConstants.LIMITER_PDR_SLOW_MAX_MS,
                LevelStageConstants.LIMITER_PDR_SLOW_MULT * self._release_ms,
            ),
        )
        self._alpha_rel_slow = DspUnitConverter.time_ms_to_coeff(slow_ms, sr)
        charge_ms = max(
            LevelStageConstants.LIMITER_PDR_CHARGE_MIN_MS,
            LevelStageConstants.LIMITER_PDR_CHARGE_RATIO * self._release_ms,
        )
        self._alpha_charge = DspUnitConverter.time_ms_to_coeff(charge_ms, sr)
        return True

    def _compute_span_samples(self) -> int:
        """Return the box-smoother span the staged lookahead maps to at the current rate."""
        sr_float = float(self._sample_rate)
        return max(0, round(self._lookahead_ms * sr_float / DspConstants.MS_PER_SEC))

    def _compute_min_window_len(self) -> int:
        """Return the sliding-minimum length the staged lookahead, hold, and truePeak map to."""
        sr_float = float(self._sample_rate)
        hold_raw = max(0, round(self._hold_ms * sr_float / DspConstants.MS_PER_SEC))
        hold_floor = (
            LevelStageConstants.LIMITER_MIN_TP_HOLD_SAMPLES
            if self._true_peak
            else LevelStageConstants.LIMITER_MIN_HOLD_SAMPLES
        )
        return self._compute_span_samples() + 1 + max(hold_floor, hold_raw)

    def _geometry_is_staged(self) -> bool:
        """Return True when the staged geometry differs from the windows currently in use."""
        return (
            self._compute_span_samples() != self._span_samples
            or self._compute_min_window_len() != self._min_window_len
            or self._active_true_peak != self._true_peak
        )

    def _reconfigure_windows(self) -> bool:
        """Rebuild the sliding-minimum and box-smoother windows for the staged geometry."""
        min_win_len = self._compute_min_window_len()
        span = self._compute_span_samples()
        if min_win_len != self._min_window_len:
            self._min_window_len = min_win_len
            self._min_win.configure(min_win_len)
        if span != self._span_samples:
            self._span_samples = span
            self._box_smooth.configure(span_samples=span, initial_value=DspConstants.ZERO)
        self._active_true_peak = self._true_peak
        return True

    def _request_geometry_change(self) -> bool:
        """Rebuild at once while cold; live, duck the output, rebuild at the null, restore.

        A no-op change (identical derived geometry) never arms a transition, so repeated
        full-state parameter echoes from the GUI leave the running limiter untouched.
        """
        if not self._has_processed:
            self._in_tp.reset()
            self._out_tp.reset()
            return self._reconfigure_windows()
        if self._geometry_pending or self._geometry_is_staged():
            self._geometry_pending = True
            self._fade.request_transition()
        return True

    def _apply_staged_geometry(self) -> bool:
        """Rebuild the windows at the fade-out null and clear the delay-aligned signal path."""
        self._geometry_pending = False
        self._reconfigure_windows()
        self._rel_fast_db = DspConstants.ZERO
        self._rel_slow_db = DspConstants.ZERO
        self._in_tp.reset()
        self._out_tp.reset()
        self._min_win.reset()
        self._box_smooth.reset(initial_value=DspConstants.ZERO)
        self._delay.reset()
        return True

    @classmethod
    def parse_ceiling_db(cls, value: object) -> ServiceResult[float]:
        """Side-effect-free ceiling range check shared by set_ceiling_db and batch validation."""
        return DspValueValidator.parse_finite_float(
            value,
            LevelStageConstants.LIMITER_MIN_CEILING_DB,
            LevelStageConstants.LIMITER_MAX_CEILING_DB,
            LevelStageConstants.LIMITER_MSG_INVALID_CEILING,
        )

    @classmethod
    def parse_release_ms(cls, value: object) -> ServiceResult[float]:
        """Side-effect-free release range check shared by set_release_ms and batch validation."""
        return DspValueValidator.parse_finite_float(
            value,
            LevelStageConstants.LIMITER_MIN_RELEASE_MS,
            LevelStageConstants.LIMITER_MAX_RELEASE_MS,
            LevelStageConstants.LIMITER_MSG_INVALID_RELEASE,
        )

    @classmethod
    def parse_lookahead_ms(cls, value: object) -> ServiceResult[float]:
        """Side-effect-free lookahead range check shared by set_lookahead_ms and validation."""
        return DspValueValidator.parse_finite_float(
            value,
            LevelStageConstants.LIMITER_MIN_LOOKAHEAD_MS,
            LevelStageConstants.LIMITER_MAX_LOOKAHEAD_MS,
            LevelStageConstants.LIMITER_MSG_INVALID_LOOKAHEAD,
        )

    @classmethod
    def parse_hold_ms(cls, value: object) -> ServiceResult[float]:
        """Side-effect-free hold range check shared by set_hold_ms and batch validation."""
        return DspValueValidator.parse_finite_float(
            value,
            LevelStageConstants.LIMITER_MIN_HOLD_MS,
            LevelStageConstants.LIMITER_MAX_HOLD_MS,
            LevelStageConstants.LIMITER_MSG_INVALID_HOLD,
        )

    def set_ceiling_db(self, value: object) -> ServiceResult[float]:
        """Validate and set ceiling target in dB within [-12.0, 0.0]."""
        parsed = self.parse_ceiling_db(value)
        ceiling = parsed.get_data()
        if parsed.is_err() or ceiling is None:
            return ServiceResult.err(parsed.get_message(), code=parsed.get_code())
        self._ceiling_db = ceiling
        self._ceiling_smoother.set_target(ceiling, immediate=not self._has_processed)
        return ServiceResult.ok(ceiling)

    def set_release_ms(self, value: object) -> ServiceResult[float]:
        """Validate and set primary release time constant in ms within [10.0, 500.0]."""
        parsed = self.parse_release_ms(value)
        release =parsed.get_data()
        if parsed.is_err() or release is None:
            return ServiceResult.err(parsed.get_message(), code=parsed.get_code())
        self._release_ms = release
        self._update_release_coeffs()
        return ServiceResult.ok(release)

    def set_lookahead_ms(self, value: object) -> ServiceResult[float]:
        """Validate and set lookahead span in ms within [0.5, 5.0]."""
        parsed = self.parse_lookahead_ms(value)
        lookahead =parsed.get_data()
        if parsed.is_err() or lookahead is None:
            return ServiceResult.err(parsed.get_message(), code=parsed.get_code())
        self._lookahead_ms = lookahead
        self._request_geometry_change()
        return ServiceResult.ok(lookahead)

    def set_hold_ms(self, value: object) -> ServiceResult[float]:
        """Validate and set hold duration in ms within [0.0, 5.0]."""
        parsed = self.parse_hold_ms(value)
        hold =parsed.get_data()
        if parsed.is_err() or hold is None:
            return ServiceResult.err(parsed.get_message(), code=parsed.get_code())
        self._hold_ms = hold
        self._request_geometry_change()
        return ServiceResult.ok(hold)

    def set_true_peak(self, flag: object) -> bool:
        """Enable or disable 4x BS.1770 polyphase True-Peak detection."""
        parsed = DspValueValidator.parse_bool(flag)
        val = parsed.get_data()
        if parsed.is_err() or val is None:
            return False
        if val != self._true_peak:
            self._true_peak = val
            self._request_geometry_change()
        return True

    def set_auto_release(self, flag: object) -> bool:
        """Enable or disable dual-stage Program-Dependent Release."""
        parsed = DspValueValidator.parse_bool(flag)
        val = parsed.get_data()
        if parsed.is_err() or val is None:
            return False
        self._auto_release = val
        return True

    def configure(self, sample_rate: int) -> bool:
        """Reconfigure sample-rate dependent windows, coefficients, and reset state."""
        if (
            isinstance(sample_rate, bool)
            or not isinstance(sample_rate, int)
            or sample_rate < DspBaseConstants.MIN_SAMPLE_RATE
            or sample_rate > DspBaseConstants.MAX_SAMPLE_RATE
        ):
            return False
        self._sample_rate = sample_rate
        self._fade.configure(
            sample_rate=sample_rate,
            fade_ms=LevelStageConstants.LIMITER_GEOMETRY_FADE_MS,
        )
        self._ceiling_smoother.configure(sample_rate=sample_rate, smooth_ms=self._smooth_ms)
        self._update_release_coeffs()
        self._geometry_pending = False
        self._reconfigure_windows()
        self._min_win.configure(self._min_window_len)
        self._box_smooth.configure(span_samples=self._span_samples, initial_value=DspConstants.ZERO)
        self._delay.configure(
            max_delay_samples=max(
                LevelStageConstants.LIMITER_MAX_DELAY_SAMPLES,
                self._span_samples + TruePeakOversampler.GROUP_DELAY_SAMPLES + 1,
            )
        )
        return self.reset()

    def process_inplace(self, buf: np.ndarray, n: int) -> bool:
        """Run 4-stage zero-overshoot brickwall limiting over buf[:n] in place."""
        if n == 0:
            return True
        if n < 0 or buf.shape[0] < n:
            return False
        self._ensure_scratch(n)
        if self._fade.is_idle():
            return self._process_block(buf[:n], n)
        return self._process_transition(buf, n)

    def _process_transition(self, buf: np.ndarray, n: int) -> bool:
        """Split buf[:n] so the staged geometry is rebuilt exactly at the fade-out null."""
        offset = 0
        while offset < n:
            if self._fade.is_idle():
                return self._process_block(buf[offset:n], n - offset)
            count = min(n - offset, self._fade.get_samples_remaining())
            if count > 0 and not self._process_block(buf[offset : offset + count], count):
                return False
            offset += count
            if self._fade.is_phase_complete():
                self._advance_geometry_transition()
        return True

    def _advance_geometry_transition(self) -> bool:
        """Walk duck, rebuild, delay refill, and restore; one phase boundary per call."""
        phase = self._fade.get_phase()
        if phase is GeometryFadePhase.FADE_OUT:
            self._apply_staged_geometry()
            self._fade.begin_refill(self.get_latency_samples())
            return True
        if phase is GeometryFadePhase.REFILL:
            self._fade.begin_restore()
            return True
        self._fade.finish()
        return True

    def _process_block(self, buf: np.ndarray, n: int) -> bool:
        """Limit buf[:n] with the active geometry and duck it while a transition ramp runs."""
        sanitized = self._sanitized_buf[:n]
        DspUnitConverter.sanitize_into(buf[:n], sanitized)

        if self._active_true_peak:
            in_peak = self._in_tp.detect_peaks_into(sanitized, self._peak_buf, n)
        else:
            np.abs(sanitized, out=self._peak_buf[:n])
            in_peak = float(np.max(self._peak_buf[:n]))

        DspUnitConverter.amp_to_db_into(
            self._peak_buf[:n],
            self._peak_db_buf[:n],
            DspPrimitiveConstants.EPSILON,
            DspBaseConstants.SILENCE_DBFS,
            LevelStageConstants.LIMITER_PEAK_CEIL_DB,
        )
        self._ceiling_smoother.fill_ramp(self._ceil_db_buf[:n], n)
        np.subtract(self._ceil_db_buf[:n], self._peak_db_buf[:n], out=self._req_db_buf[:n])
        np.minimum(self._req_db_buf[:n], DspConstants.ZERO, out=self._req_db_buf[:n])

        self._min_win.process_block_into(self._req_db_buf, self._min_db_buf, n)

        min_list = self._min_db_buf[:n].tolist()
        rel_buf = self._rel_db_buf
        rf = self._rel_fast_db
        rs = self._rel_slow_db
        a_fast = self._alpha_rel_fast
        if self._auto_release:
            a_slow_decay = self._alpha_rel_slow
            a_slow_charge = self._alpha_charge
            one_minus_decay = DspConstants.UNITY - a_slow_decay
            one_minus_charge = DspConstants.UNITY - a_slow_charge
            for idx, m_val in enumerate(min_list):
                decayed_fast = a_fast * rf
                rf = m_val if m_val < decayed_fast else decayed_fast
                if rf < rs:
                    rs_cand = a_slow_charge * rs + one_minus_charge * rf
                else:
                    rs_cand = a_slow_decay * rs + one_minus_decay * rf
                rs = m_val if m_val < rs_cand else rs_cand
                rel_buf[idx] = rf if rf < rs else rs
        else:
            for idx, m_val in enumerate(min_list):
                decayed_fast = a_fast * rf
                rf = m_val if m_val < decayed_fast else decayed_fast
                rel_buf[idx] = rf
            rs = rf
        self._rel_fast_db = rf
        self._rel_slow_db = rs

        self._box_smooth.process_block_into(self._rel_db_buf, self._gain_db_buf, n)
        DspUnitConverter.db_to_linear_into(self._gain_db_buf[:n], self._gain_lin_buf[:n])

        latency = self.get_latency_samples()
        self._delay.write_and_read(sanitized, self._delayed_buf[:n], latency)
        np.multiply(self._delayed_buf[:n], self._gain_lin_buf[:n], out=buf[:n], casting="unsafe")
        if not self._fade.is_idle() and not self._fade.apply_ramp_into(buf, n):
            return False

        if self._active_true_peak:
            out_peak = self._out_tp.detect_peaks_into(buf, self._out_peak_buf, n)
        else:
            np.abs(buf[:n], out=self._out_peak_buf[:n])
            out_peak = float(np.max(self._out_peak_buf[:n]))

        self._last_gain_reduction_db = float(np.min(self._gain_db_buf[:n]))
        self._last_input_true_peak_dbtp = DspUnitConverter.linear_to_db(
            in_peak, floor_db=DspBaseConstants.SILENCE_DBFS
        )
        self._last_output_true_peak_dbtp = DspUnitConverter.linear_to_db(
            out_peak, floor_db=DspBaseConstants.SILENCE_DBFS
        )
        self._has_processed = True
        return True

    def get_latency_samples(self) -> int:
        """Return exact integer audio delay alignment in samples."""
        if self._active_true_peak:
            return self._span_samples + TruePeakOversampler.GROUP_DELAY_SAMPLES
        return self._span_samples

    def get_ceiling_db(self) -> float:
        """Return configured ceiling in dBFS / dBTP."""
        return self._ceiling_db

    def get_release_ms(self) -> float:
        """Return configured release time constant in ms."""
        return self._release_ms

    def get_lookahead_ms(self) -> float:
        """Return configured lookahead duration in ms."""
        return self._lookahead_ms

    def get_hold_ms(self) -> float:
        """Return configured hold duration in ms."""
        return self._hold_ms

    def get_true_peak(self) -> bool:
        """Return whether 4x True-Peak detection is enabled."""
        return self._true_peak

    def get_active_true_peak(self) -> bool:
        """Return the True-Peak flag the active geometry uses until a staged change lands."""
        return self._active_true_peak

    def get_geometry_fade_phase(self) -> GeometryFadePhase:
        """Return the live geometry transition phase (idle when no change is running)."""
        return self._fade.get_phase()

    def get_geometry_fade_ms(self) -> float:
        """Return the fade-out and fade-in ramp length applied to a live geometry change."""
        return self._fade.get_fade_ms()

    def is_geometry_transition_active(self) -> bool:
        """Return True while a staged geometry change is ducking, rebuilding, or restoring."""
        return self._geometry_pending or self._fade.get_phase().is_active()

    def get_auto_release(self) -> bool:
        """Return whether dual-stage Program-Dependent Release is enabled."""
        return self._auto_release

    def get_last_gain_reduction_db(self) -> float:
        """Return deepest gain reduction (<= 0.0 dB) from the most recent block."""
        return self._last_gain_reduction_db

    def get_last_input_true_peak_dbtp(self) -> float:
        """Return input peak level in dBTP (or dBFS if true_peak is False) of latest block."""
        return self._last_input_true_peak_dbtp

    def get_last_output_true_peak_dbtp(self) -> float:
        """Return output peak level in dBTP (or dBFS if true_peak is False) of latest block."""
        return self._last_output_true_peak_dbtp

    def is_limiting(self) -> bool:
        """Return True when gain reduction exceeds active limiting threshold."""
        return self._last_gain_reduction_db < LevelStageConstants.LIMITER_ACTIVE_GR_THRESHOLD_DB

    def reset(self) -> bool:
        """Clear all detector, delay, release, smoother, transition, and telemetry states."""
        self._has_processed = False
        self._geometry_pending = False
        self._fade.reset()
        self._reconfigure_windows()
        self._rel_fast_db = DspConstants.ZERO
        self._rel_slow_db = DspConstants.ZERO
        self._last_gain_reduction_db = DspConstants.ZERO
        self._last_input_true_peak_dbtp = DspBaseConstants.SILENCE_DBFS
        self._last_output_true_peak_dbtp = DspBaseConstants.SILENCE_DBFS
        self._ceiling_smoother.reset(self._ceiling_db)
        self._in_tp.reset()
        self._out_tp.reset()
        self._min_win.reset()
        self._box_smooth.reset(initial_value=DspConstants.ZERO)
        self._delay.reset()
        return True
