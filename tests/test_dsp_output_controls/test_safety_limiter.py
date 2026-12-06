"""Unit tests for SafetyLimiter (4-stage zero-overshoot Signalsmith brickwall limiter)."""

import math
from collections.abc import Callable

import numpy as np

from src.dsp_math import DspUnitConverter, TruePeakOversampler
from src.dsp_output_controls import (
    GeometryFadePhase,
    ILevelStage,
    LevelStageConstants,
    SafetyLimiter,
)
from tests.support.sample_audio import SampleAudio


class TestSafetyLimiter:
    """Zero-overshoot brickwall proof, passband transparency, validation, and invariance."""

    RATE: int = 48000

    @classmethod
    def _run_blocks(cls, limiter: SafetyLimiter, sig: np.ndarray, block: int = 128) -> np.ndarray:
        out = sig.astype(np.float32).copy()
        for pos in range(0, out.shape[0], block):
            cnt = min(block, out.shape[0] - pos)
            assert limiter.m_process_inplace(out[pos : pos + cnt], cnt) is True
        return out

    @classmethod
    def _measure_independent_true_peak_db(cls, sig: np.ndarray) -> float:
        probe = TruePeakOversampler()
        peaks = np.zeros(128, dtype=np.float64)
        max_pk = 0.0
        for pos in range(0, sig.shape[0], 128):
            cnt = min(128, sig.shape[0] - pos)
            blk_pk = probe.m_detect_peaks_into(sig[pos : pos + cnt], peaks[:cnt], cnt)
            if blk_pk > max_pk:
                max_pk = blk_pk
        return DspUnitConverter.s_LinearToDb(max_pk, floor_db=-120.0)

    def test_implements_ilevel_stage_and_defaults(self) -> None:
        limiter = SafetyLimiter(sample_rate=self.RATE)
        assert isinstance(limiter, ILevelStage)
        assert limiter.m_get_ceiling_db() == -1.0
        assert limiter.m_get_release_ms() == 35.0
        assert limiter.m_get_lookahead_ms() == 1.5
        assert limiter.m_get_hold_ms() == 0.5
        assert limiter.m_get_true_peak() is True
        assert limiter.m_get_auto_release() is True
        assert limiter.m_get_latency_samples() == 78

    def test_zero_overshoot_on_impulse_nyquist_and_12khz_isp(self) -> None:
        ceiling_db = -1.0
        tol_db = 0.02

        impulse = np.zeros(1024, dtype=np.float32)
        impulse[200] = 4.0
        lim_imp = SafetyLimiter(sample_rate=self.RATE, ceiling_db=ceiling_db)
        out_imp = self._run_blocks(lim_imp, impulse)
        assert np.isfinite(out_imp).all()
        assert DspUnitConverter.s_LinearToDb(float(np.max(np.abs(out_imp)))) <= ceiling_db + tol_db
        assert self._measure_independent_true_peak_db(out_imp) <= ceiling_db + tol_db

        nyq = np.array([4.0 if i % 2 == 0 else -4.0 for i in range(2048)], dtype=np.float32)
        lim_nyq = SafetyLimiter(sample_rate=self.RATE, ceiling_db=ceiling_db)
        out_nyq = self._run_blocks(lim_nyq, nyq)
        assert DspUnitConverter.s_LinearToDb(float(np.max(np.abs(out_nyq)))) <= ceiling_db + tol_db
        assert self._measure_independent_true_peak_db(out_nyq) <= ceiling_db + tol_db

        idx = np.arange(4800, dtype=np.float64)
        isp = (2.0 * np.sin(2.0 * math.pi * 0.25 * idx + math.pi / 4.0)).astype(np.float32)
        lim_isp = SafetyLimiter(sample_rate=self.RATE, ceiling_db=ceiling_db)
        out_isp = self._run_blocks(lim_isp, isp)
        assert self._measure_independent_true_peak_db(out_isp) <= ceiling_db + tol_db
        assert lim_isp.m_is_limiting() is True

    def test_real_vocal_plus_18db_boost_and_block_split_invariance(self) -> None:
        clip = SampleAudio.seconds(3.0, offset_s=2.0)
        boosted = (clip * DspUnitConverter.s_DbToLinear(18.0)).astype(np.float32)
        lim_64 = SafetyLimiter(sample_rate=self.RATE, ceiling_db=-1.0)
        lim_128 = SafetyLimiter(sample_rate=self.RATE, ceiling_db=-1.0)
        out_64 = self._run_blocks(lim_64, boosted, block=64)
        out_128 = self._run_blocks(lim_128, boosted, block=128)
        assert np.isfinite(out_64).all()
        np.testing.assert_allclose(out_64, out_128, atol=1e-6, rtol=0.0)
        assert self._measure_independent_true_peak_db(out_128) <= -1.0 + 0.02
        assert DspUnitConverter.s_LinearToDb(float(np.max(np.abs(out_128)))) <= -1.0 + 0.02

    def test_transparent_passband_below_ceiling_after_latency(self) -> None:
        limiter = SafetyLimiter(sample_rate=self.RATE, ceiling_db=-1.0)
        lat = limiter.m_get_latency_samples()
        t = np.arange(4096, dtype=np.float64) / float(self.RATE)
        quiet = (0.25 * np.sin(2.0 * math.pi * 1000.0 * t)).astype(np.float32)
        out = self._run_blocks(limiter, quiet, block=128)
        np.testing.assert_allclose(out[lat:], quiet[:-lat], atol=1e-6)
        assert limiter.m_get_last_gain_reduction_db() == 0.0
        assert limiter.m_is_limiting() is False

    def test_sample_peak_mode_validation_and_non_finite_scrub(self) -> None:
        limiter = SafetyLimiter(sample_rate=self.RATE, true_peak=False, auto_release=False)
        assert limiter.m_get_latency_samples() == 72
        assert limiter.m_set_ceiling_db(True).m_is_err()
        assert limiter.m_set_ceiling_db(-15.0).m_is_err()
        assert limiter.m_set_release_ms(2.0).m_is_err()
        assert limiter.m_set_lookahead_ms(0.1).m_is_err()
        assert limiter.m_set_hold_ms(10.0).m_is_err()
        assert limiter.m_set_true_peak("yes") is False
        assert limiter.m_set_auto_release(1) is False
        assert limiter.m_configure(0) is False

        dirty = np.array(
            [0.0, float("nan"), float("inf"), -float("inf"), 2.0] + [0.0] * 123, dtype=np.float32
        )
        assert limiter.m_process_inplace(dirty, 128) is True
        assert np.isfinite(dirty).all()
        assert float(np.max(np.abs(dirty))) <= DspUnitConverter.s_DbToLinear(-1.0) + 1e-3

    def test_dual_stage_pdr_recovers_faster_on_short_spike_than_sustained_burst(self) -> None:
        amp = DspUnitConverter.s_DbToLinear(12.0)
        tail_samples = 4800  # 100 ms at 48 kHz
        short_burst = np.concatenate(
            [np.full(144, amp, dtype=np.float32), np.zeros(tail_samples, dtype=np.float32)]
        )
        sustained_burst = np.concatenate(
            [np.full(24000, amp, dtype=np.float32), np.zeros(tail_samples, dtype=np.float32)]
        )

        lim_short = SafetyLimiter(
            sample_rate=self.RATE, ceiling_db=-1.0, release_ms=35.0, auto_release=True
        )
        self._run_blocks(lim_short, short_burst, block=128)
        gr_after_short = lim_short.m_get_last_gain_reduction_db()

        lim_long = SafetyLimiter(
            sample_rate=self.RATE, ceiling_db=-1.0, release_ms=35.0, auto_release=True
        )
        self._run_blocks(lim_long, sustained_burst, block=128)
        gr_after_sustained = lim_long.m_get_last_gain_reduction_db()

        lim_fixed = SafetyLimiter(
            sample_rate=self.RATE, ceiling_db=-1.0, release_ms=35.0, auto_release=False
        )
        self._run_blocks(lim_fixed, sustained_burst, block=128)
        gr_fixed_rel = lim_fixed.m_get_last_gain_reduction_db()

        assert abs(gr_after_short) < abs(gr_after_sustained)
        assert abs(gr_fixed_rel) < abs(gr_after_sustained)

        # Runtime ceiling change lowers output ceiling smoothly on subsequent loud audio
        assert lim_fixed.m_set_ceiling_db(-3.0).m_is_ok()
        t = np.arange(4096, dtype=np.float64) / float(self.RATE)
        loud_tone = (amp * np.sin(2.0 * math.pi * 1000.0 * t)).astype(np.float32)
        out_lowered = self._run_blocks(lim_fixed, loud_tone, block=128)
        assert self._measure_independent_true_peak_db(out_lowered[2048:]) <= -3.0 + 0.05


class LiveGeometryConstants:
    """Fixtures for the live geometry-change (`KD-005`) and steady-state vector tests."""

    RATE: int = 48000
    BLOCK: int = 128
    SMALL_BLOCK: int = 64
    LARGE_BLOCK: int = 512
    TONE_DBFS: float = 9.5
    TONE_SECONDS: float = 0.6
    CEILING_DB: float = -1.0
    TOLERANCE_DB: float = 0.02
    CHANGE_AT: int = 9600
    BLOCK_ALIGNED_CHANGE_AT: int = 10240
    FAST_LATENCY_SAMPLES: int = 78
    SMOOTH_LATENCY_SAMPLES: int = 150
    SAMPLE_PEAK_LATENCY_SAMPLES: int = 72
    SMOOTH_RELEASE_MS: float = 75.0
    SMOOTH_LOOKAHEAD_MS: float = 3.0
    SMOOTH_HOLD_MS: float = 1.0
    WIDE_LOOKAHEAD_MS: float = 5.0
    LONG_HOLD_MS: float = 2.0
    SWEEP_FREQUENCIES_HZ: tuple = (180.0, 3000.0, 11000.0)
    SWEEP_LOOKAHEAD_MS: tuple = (0.5, 3.0)
    GOLDEN_SECONDS: float = 0.5
    GOLDEN_RELEASE_MS: float = 35.0
    GOLDEN_LOOKAHEAD_MS: float = 1.5
    GOLDEN_HOLD_MS: float = 0.5
    GOLDEN_ATOL: float = 1e-7
    GOLDEN_RTOL: float = 1e-6
    GOLDEN_SUM_ATOL: float = 1e-4
    GOLDEN_GR_ATOL: float = 1e-6
    GOLDEN_1K_MAX_ABS: float = 0.890564144
    GOLDEN_1K_SUM: float = 11.284013368
    GOLDEN_1K_GAIN_REDUCTION_DB: float = -10.506695765
    GOLDEN_1K_HEAD: tuple = (
        0.0,
        0.11650006,
        0.23081255,
        0.34108263,
        0.44548702,
        0.54227263,
        0.62979758,
        0.70656735,
    )
    GOLDEN_1K_TAIL: tuple = (
        0.86021894,
        0.8829453,
        0.89056414,
        0.8829453,
        0.86021894,
        0.82277399,
        0.77125126,
        0.70653206,
    )
    GOLDEN_3K_MAX_ABS: float = 0.885116160
    GOLDEN_3K_SUM: float = 0.338866740
    GOLDEN_3K_GAIN_REDUCTION_DB: float = -10.560230453
    GOLDEN_3K_HEAD: tuple = (
        0.0,
        0.33874971,
        0.6258924,
        0.81775045,
        0.88511616,
        0.81773335,
        0.62586176,
        0.33871228,
    )
    GOLDEN_3K_TAIL: tuple = (
        -0.62585467,
        -0.81771857,
        -0.88509214,
        -0.81771857,
        -0.62585467,
        -0.3387101,
        0.0,
        0.3387101,
    )


class TestSafetyLimiterLiveGeometry:
    """A live window rebuild must duck, rebuild at the null, and restore without overshoot."""

    @classmethod
    def _tone(
        cls,
        freq_hz: float,
        seconds: float = LiveGeometryConstants.TONE_SECONDS,
    ) -> np.ndarray:
        fix = LiveGeometryConstants
        count = int(fix.RATE * seconds)
        t = np.arange(count, dtype=np.float64) / float(fix.RATE)
        amp = DspUnitConverter.s_DbToLinear(fix.TONE_DBFS)
        return (amp * np.sin(2.0 * math.pi * freq_hz * t)).astype(np.float32)

    @classmethod
    def _measure_true_peak_db(cls, sig: np.ndarray) -> float:
        fix = LiveGeometryConstants
        probe = TruePeakOversampler()
        peaks = np.zeros(fix.BLOCK, dtype=np.float64)
        worst = 0.0
        for pos in range(0, sig.shape[0], fix.BLOCK):
            cnt = min(fix.BLOCK, sig.shape[0] - pos)
            worst = max(worst, probe.m_detect_peaks_into(sig[pos : pos + cnt], peaks[:cnt], cnt))
        return DspUnitConverter.s_LinearToDb(worst, floor_db=-120.0)

    @classmethod
    def _run(
        cls,
        limiter: SafetyLimiter,
        sig: np.ndarray,
        change_at: int,
        change: Callable[[SafetyLimiter], object] | None,
        block: int,
    ) -> np.ndarray:
        """Process sig in blocks, applying change once at the first block starting at change_at."""
        out = sig.astype(np.float32).copy()
        pending = change
        for pos in range(0, out.shape[0], block):
            cnt = min(block, out.shape[0] - pos)
            if pending is not None and pos >= change_at:
                pending(limiter)
                pending = None
            assert limiter.m_process_inplace(out[pos : pos + cnt], cnt) is True
        return out

    @classmethod
    def _loud_limiter(cls) -> SafetyLimiter:
        return SafetyLimiter(
            sample_rate=LiveGeometryConstants.RATE,
            ceiling_db=LiveGeometryConstants.CEILING_DB,
        )

    @classmethod
    def _warm_up(cls, limiter: SafetyLimiter, sig: np.ndarray) -> bool:
        """Push enough loud audio that the limiter is deep in gain reduction."""
        fix = LiveGeometryConstants
        for pos in range(0, fix.CHANGE_AT, fix.BLOCK):
            cnt = min(fix.BLOCK, sig.shape[0] - pos)
            limiter.m_process_inplace(sig[pos : pos + cnt].copy(), cnt)
        return limiter.m_is_limiting()

    @classmethod
    def _assert_holds_ceiling(cls, out: np.ndarray) -> bool:
        """Assert an independent 4x True-Peak probe never exceeds the configured ceiling."""
        fix = LiveGeometryConstants
        peak = cls._measure_true_peak_db(out)
        assert peak <= fix.CEILING_DB + fix.TOLERANCE_DB, peak
        assert np.isfinite(out).all()
        return True

    def test_live_lookahead_change_holds_the_ceiling(self) -> None:
        fix = LiveGeometryConstants
        for freq in fix.SWEEP_FREQUENCIES_HZ:
            for target in fix.SWEEP_LOOKAHEAD_MS:
                limiter = self._loud_limiter()
                out = self._run(
                    limiter,
                    self._tone(freq),
                    fix.CHANGE_AT,
                    lambda lim, ms=target: lim.m_set_lookahead_ms(ms),
                    fix.BLOCK,
                )
                assert limiter.m_get_lookahead_ms() == target
                assert self._assert_holds_ceiling(out) is True

    def test_live_reaction_mode_timing_change_holds_the_ceiling(self) -> None:
        fix = LiveGeometryConstants

        def to_smooth(lim: SafetyLimiter) -> bool:
            assert lim.m_set_release_ms(fix.SMOOTH_RELEASE_MS).m_is_ok()
            assert lim.m_set_lookahead_ms(fix.SMOOTH_LOOKAHEAD_MS).m_is_ok()
            return lim.m_set_hold_ms(fix.SMOOTH_HOLD_MS).m_is_ok()

        for freq in fix.SWEEP_FREQUENCIES_HZ:
            limiter = self._loud_limiter()
            out = self._run(
                limiter,
                self._tone(freq),
                fix.CHANGE_AT,
                to_smooth,
                fix.BLOCK,
            )
            assert self._assert_holds_ceiling(out) is True
            assert limiter.m_get_latency_samples() == fix.SMOOTH_LATENCY_SAMPLES

    def test_live_hold_and_wide_lookahead_change_hold_the_ceiling(self) -> None:
        fix = LiveGeometryConstants
        changes: tuple[tuple[str, Callable[[SafetyLimiter], object]], ...] = (
            ("hold", lambda lim: lim.m_set_hold_ms(fix.LONG_HOLD_MS)),
            ("lookahead", lambda lim: lim.m_set_lookahead_ms(fix.WIDE_LOOKAHEAD_MS)),
        )
        for freq in fix.SWEEP_FREQUENCIES_HZ:
            for name, change in changes:
                out = self._run(
                    self._loud_limiter(),
                    self._tone(freq),
                    fix.CHANGE_AT,
                    change,
                    fix.BLOCK,
                )
                peak = self._measure_true_peak_db(out)
                assert peak <= fix.CEILING_DB + fix.TOLERANCE_DB, f"{name} @{freq}: {peak}"

    def test_geometry_change_is_staged_until_the_fade_out_null(self) -> None:
        limiter = self._loud_limiter()
        sig = self._tone(1000.0)
        assert self._warm_up(limiter, sig) is True
        assert limiter.m_is_geometry_transition_active() is False
        assert limiter.m_get_geometry_fade_ms() == LevelStageConstants.LIMITER_GEOMETRY_FADE_MS
        assert limiter.m_get_latency_samples() == LiveGeometryConstants.FAST_LATENCY_SAMPLES

        assert limiter.m_set_lookahead_ms(LiveGeometryConstants.SMOOTH_LOOKAHEAD_MS).m_is_ok()
        assert limiter.m_get_lookahead_ms() == LiveGeometryConstants.SMOOTH_LOOKAHEAD_MS
        assert limiter.m_is_geometry_transition_active() is True
        assert limiter.m_get_geometry_fade_phase() is GeometryFadePhase.FADE_OUT
        # The old delay alignment stays in force until the duck reaches its null.
        assert limiter.m_get_latency_samples() == LiveGeometryConstants.FAST_LATENCY_SAMPLES

        block = np.zeros(LiveGeometryConstants.BLOCK, dtype=np.float32)
        assert limiter.m_process_inplace(block, LiveGeometryConstants.BLOCK) is True
        assert limiter.m_get_geometry_fade_phase() is GeometryFadePhase.REFILL

        assert limiter.m_process_inplace(block, LiveGeometryConstants.BLOCK) is True
        assert limiter.m_process_inplace(block, LiveGeometryConstants.BLOCK) is True
        assert limiter.m_get_geometry_fade_phase() is GeometryFadePhase.IDLE
        assert limiter.m_is_geometry_transition_active() is False
        assert limiter.m_get_latency_samples() == LiveGeometryConstants.SMOOTH_LATENCY_SAMPLES

    def test_no_op_geometry_change_never_ducks_the_output(self) -> None:
        fix = LiveGeometryConstants
        sig = self._tone(3000.0)
        reference = self._run(
            self._loud_limiter(),
            sig,
            fix.CHANGE_AT,
            None,
            fix.BLOCK,
        )

        def echo_current(lim: SafetyLimiter) -> bool:
            assert lim.m_set_lookahead_ms(lim.m_get_lookahead_ms()).m_is_ok()
            assert lim.m_set_hold_ms(lim.m_get_hold_ms()).m_is_ok()
            return lim.m_set_true_peak(lim.m_get_true_peak()) is True

        echoed_limiter = self._loud_limiter()
        echoed = self._run(
            echoed_limiter,
            sig,
            fix.CHANGE_AT,
            echo_current,
            fix.BLOCK,
        )
        np.testing.assert_array_equal(reference, echoed)
        assert echoed_limiter.m_is_geometry_transition_active() is False

    def test_transition_is_sample_exact_across_block_sizes(self) -> None:
        sig = self._tone(3000.0)
        at = LiveGeometryConstants.BLOCK_ALIGNED_CHANGE_AT
        small = self._run(
            self._loud_limiter(),
            sig,
            at,
            lambda lim: lim.m_set_lookahead_ms(LiveGeometryConstants.SMOOTH_LOOKAHEAD_MS),
            LiveGeometryConstants.SMALL_BLOCK,
        )
        large = self._run(
            self._loud_limiter(),
            sig,
            at,
            lambda lim: lim.m_set_lookahead_ms(LiveGeometryConstants.SMOOTH_LOOKAHEAD_MS),
            LiveGeometryConstants.LARGE_BLOCK,
        )
        np.testing.assert_array_equal(small, large)
        assert self._measure_true_peak_db(large) <= (
            LiveGeometryConstants.CEILING_DB + LiveGeometryConstants.TOLERANCE_DB
        )

    def test_true_peak_toggle_mid_stream_stages_the_detector_switch(self) -> None:
        limiter = self._loud_limiter()
        sig = self._tone(3000.0)
        assert self._warm_up(limiter, sig) is True
        assert limiter.m_set_true_peak(False) is True
        assert limiter.m_get_true_peak() is False
        # The active detector and latency only flip at the rebuild null.
        assert limiter.m_get_active_true_peak() is True
        assert limiter.m_get_latency_samples() == LiveGeometryConstants.FAST_LATENCY_SAMPLES
        for _ in range(4):
            block = np.zeros(LiveGeometryConstants.BLOCK, dtype=np.float32)
            assert limiter.m_process_inplace(block, LiveGeometryConstants.BLOCK) is True
        assert limiter.m_get_active_true_peak() is False
        assert limiter.m_get_latency_samples() == LiveGeometryConstants.SAMPLE_PEAK_LATENCY_SAMPLES

    def test_reset_applies_staged_geometry_and_cancels_the_transition(self) -> None:
        limiter = self._loud_limiter()
        sig = self._tone(1000.0)
        assert self._warm_up(limiter, sig) is True
        assert limiter.m_set_lookahead_ms(LiveGeometryConstants.SMOOTH_LOOKAHEAD_MS).m_is_ok()
        assert limiter.m_is_geometry_transition_active() is True
        assert limiter.m_reset() is True
        assert limiter.m_get_geometry_fade_phase() is GeometryFadePhase.IDLE
        assert limiter.m_is_geometry_transition_active() is False
        assert limiter.m_get_latency_samples() == LiveGeometryConstants.SMOOTH_LATENCY_SAMPLES

    @classmethod
    def _golden_limiter(cls) -> SafetyLimiter:
        fix = LiveGeometryConstants
        return SafetyLimiter(
            sample_rate=fix.RATE,
            ceiling_db=fix.CEILING_DB,
            release_ms=fix.GOLDEN_RELEASE_MS,
            lookahead_ms=fix.GOLDEN_LOOKAHEAD_MS,
            hold_ms=fix.GOLDEN_HOLD_MS,
        )

    def _assert_matches_recorded_vector(
        self,
        freq: float,
        max_abs: float,
        total: float,
        gain_reduction_db: float,
        head: tuple,
        tail: tuple,
    ) -> bool:
        """Compare a no-reconfigure run against the vector recorded from the pre-fix code."""
        fix = LiveGeometryConstants
        sig = self._tone(freq, fix.GOLDEN_SECONDS)
        limiter = self._golden_limiter()
        out = self._run(limiter, sig, 0, None, fix.BLOCK)
        latency = limiter.m_get_latency_samples()
        assert latency == fix.FAST_LATENCY_SAMPLES
        np.testing.assert_allclose(
            out[latency : latency + len(head)],
            np.asarray(head, dtype=np.float32),
            rtol=fix.GOLDEN_RTOL,
            atol=fix.GOLDEN_ATOL,
        )
        np.testing.assert_allclose(
            out[-len(tail) :],
            np.asarray(tail, dtype=np.float32),
            rtol=fix.GOLDEN_RTOL,
            atol=fix.GOLDEN_ATOL,
        )
        assert abs(float(np.max(np.abs(out))) - max_abs) <= fix.GOLDEN_ATOL
        assert abs(float(np.sum(out.astype(np.float64))) - total) <= fix.GOLDEN_SUM_ATOL
        assert abs(limiter.m_get_last_gain_reduction_db() - gain_reduction_db) <= fix.GOLDEN_GR_ATOL
        # Determinism: an identically configured stage reproduces the very same bytes.
        again = self._run(self._golden_limiter(), sig, 0, None, fix.BLOCK)
        np.testing.assert_array_equal(out, again)
        return True

    def test_steady_state_reproduces_the_recorded_pre_fade_vector(self) -> None:
        """Golden guard: the KD-005 fade must not alter processing when no change is requested."""
        fix = LiveGeometryConstants
        assert self._assert_matches_recorded_vector(
            1000.0,
            fix.GOLDEN_1K_MAX_ABS,
            fix.GOLDEN_1K_SUM,
            fix.GOLDEN_1K_GAIN_REDUCTION_DB,
            fix.GOLDEN_1K_HEAD,
            fix.GOLDEN_1K_TAIL,
        ) is True
        assert self._assert_matches_recorded_vector(
            3000.0,
            fix.GOLDEN_3K_MAX_ABS,
            fix.GOLDEN_3K_SUM,
            fix.GOLDEN_3K_GAIN_REDUCTION_DB,
            fix.GOLDEN_3K_HEAD,
            fix.GOLDEN_3K_TAIL,
        ) is True

