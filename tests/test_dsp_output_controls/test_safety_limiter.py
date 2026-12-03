"""Unit tests for SafetyLimiter (4-stage zero-overshoot Signalsmith brickwall limiter)."""

import math

import numpy as np

from src.dsp_math import DspUnitConverter, TruePeakOversampler
from src.dsp_output_controls import ILevelStage, SafetyLimiter
from tests.support.sample_audio import SampleAudio


class TestSafetyLimiter:
    """Zero-overshoot brickwall proof, passband transparency, validation, and invariance."""

    RATE: int = 48000

    @classmethod
    def _run_blocks(cls, limiter: SafetyLimiter, sig: np.ndarray, block: int = 128) -> np.ndarray:
        out = sig.astype(np.float32).copy()
        for pos in range(0, out.shape[0], block):
            cnt = min(block, out.shape[0] - pos)
            assert limiter.process_inplace(out[pos : pos + cnt], cnt) is True
        return out

    @classmethod
    def _measure_independent_true_peak_db(cls, sig: np.ndarray) -> float:
        probe = TruePeakOversampler()
        peaks = np.zeros(128, dtype=np.float64)
        max_pk = 0.0
        for pos in range(0, sig.shape[0], 128):
            cnt = min(128, sig.shape[0] - pos)
            blk_pk = probe.detect_peaks_into(sig[pos : pos + cnt], peaks[:cnt], cnt)
            if blk_pk > max_pk:
                max_pk = blk_pk
        return DspUnitConverter.linear_to_db(max_pk, floor_db=-120.0)

    def test_implements_ilevel_stage_and_defaults(self) -> None:
        limiter = SafetyLimiter(sample_rate=self.RATE)
        assert isinstance(limiter, ILevelStage)
        assert limiter.get_ceiling_db() == -1.0
        assert limiter.get_release_ms() == 35.0
        assert limiter.get_lookahead_ms() == 1.5
        assert limiter.get_hold_ms() == 0.5
        assert limiter.get_true_peak() is True
        assert limiter.get_auto_release() is True
        assert limiter.get_latency_samples() == 78

    def test_zero_overshoot_on_impulse_nyquist_and_12khz_isp(self) -> None:
        ceiling_db = -1.0
        tol_db = 0.02

        impulse = np.zeros(1024, dtype=np.float32)
        impulse[200] = 4.0
        lim_imp = SafetyLimiter(sample_rate=self.RATE, ceiling_db=ceiling_db)
        out_imp = self._run_blocks(lim_imp, impulse)
        assert np.isfinite(out_imp).all()
        assert DspUnitConverter.linear_to_db(float(np.max(np.abs(out_imp)))) <= ceiling_db + tol_db
        assert self._measure_independent_true_peak_db(out_imp) <= ceiling_db + tol_db

        nyq = np.array([4.0 if i % 2 == 0 else -4.0 for i in range(2048)], dtype=np.float32)
        lim_nyq = SafetyLimiter(sample_rate=self.RATE, ceiling_db=ceiling_db)
        out_nyq = self._run_blocks(lim_nyq, nyq)
        assert DspUnitConverter.linear_to_db(float(np.max(np.abs(out_nyq)))) <= ceiling_db + tol_db
        assert self._measure_independent_true_peak_db(out_nyq) <= ceiling_db + tol_db

        idx = np.arange(4800, dtype=np.float64)
        isp = (2.0 * np.sin(2.0 * math.pi * 0.25 * idx + math.pi / 4.0)).astype(np.float32)
        lim_isp = SafetyLimiter(sample_rate=self.RATE, ceiling_db=ceiling_db)
        out_isp = self._run_blocks(lim_isp, isp)
        assert self._measure_independent_true_peak_db(out_isp) <= ceiling_db + tol_db
        assert lim_isp.is_limiting() is True

    def test_real_vocal_plus_18db_boost_and_block_split_invariance(self) -> None:
        clip = SampleAudio.seconds(3.0, offset_s=2.0)
        boosted = (clip * DspUnitConverter.db_to_linear(18.0)).astype(np.float32)
        lim_64 = SafetyLimiter(sample_rate=self.RATE, ceiling_db=-1.0)
        lim_128 = SafetyLimiter(sample_rate=self.RATE, ceiling_db=-1.0)
        out_64 = self._run_blocks(lim_64, boosted, block=64)
        out_128 = self._run_blocks(lim_128, boosted, block=128)
        assert np.isfinite(out_64).all()
        np.testing.assert_allclose(out_64, out_128, atol=1e-6, rtol=0.0)
        assert self._measure_independent_true_peak_db(out_128) <= -1.0 + 0.02
        assert DspUnitConverter.linear_to_db(float(np.max(np.abs(out_128)))) <= -1.0 + 0.02

    def test_transparent_passband_below_ceiling_after_latency(self) -> None:
        limiter = SafetyLimiter(sample_rate=self.RATE, ceiling_db=-1.0)
        lat = limiter.get_latency_samples()
        t = np.arange(4096, dtype=np.float64) / float(self.RATE)
        quiet = (0.25 * np.sin(2.0 * math.pi * 1000.0 * t)).astype(np.float32)
        out = self._run_blocks(limiter, quiet, block=128)
        np.testing.assert_allclose(out[lat:], quiet[:-lat], atol=1e-6)
        assert limiter.get_last_gain_reduction_db() == 0.0
        assert limiter.is_limiting() is False

    def test_sample_peak_mode_validation_and_non_finite_scrub(self) -> None:
        limiter = SafetyLimiter(sample_rate=self.RATE, true_peak=False, auto_release=False)
        assert limiter.get_latency_samples() == 72
        assert limiter.set_ceiling_db(True).is_err()
        assert limiter.set_ceiling_db(-15.0).is_err()
        assert limiter.set_release_ms(2.0).is_err()
        assert limiter.set_lookahead_ms(0.1).is_err()
        assert limiter.set_hold_ms(10.0).is_err()
        assert limiter.set_true_peak("yes") is False
        assert limiter.set_auto_release(1) is False
        assert limiter.configure(0) is False

        dirty = np.array(
            [0.0, float("nan"), float("inf"), -float("inf"), 2.0] + [0.0] * 123, dtype=np.float32
        )
        assert limiter.process_inplace(dirty, 128) is True
        assert np.isfinite(dirty).all()
        assert float(np.max(np.abs(dirty))) <= DspUnitConverter.db_to_linear(-1.0) + 1e-3

    def test_dual_stage_pdr_recovers_faster_on_short_spike_than_sustained_burst(self) -> None:
        amp = DspUnitConverter.db_to_linear(12.0)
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
        gr_after_short = lim_short.get_last_gain_reduction_db()

        lim_long = SafetyLimiter(
            sample_rate=self.RATE, ceiling_db=-1.0, release_ms=35.0, auto_release=True
        )
        self._run_blocks(lim_long, sustained_burst, block=128)
        gr_after_sustained = lim_long.get_last_gain_reduction_db()

        lim_fixed = SafetyLimiter(
            sample_rate=self.RATE, ceiling_db=-1.0, release_ms=35.0, auto_release=False
        )
        self._run_blocks(lim_fixed, sustained_burst, block=128)
        gr_fixed_rel = lim_fixed.get_last_gain_reduction_db()

        assert abs(gr_after_short) < abs(gr_after_sustained)
        assert abs(gr_fixed_rel) < abs(gr_after_sustained)

        # Runtime ceiling change lowers output ceiling smoothly on subsequent loud audio
        assert lim_fixed.set_ceiling_db(-3.0).is_ok()
        t = np.arange(4096, dtype=np.float64) / float(self.RATE)
        loud_tone = (amp * np.sin(2.0 * math.pi * 1000.0 * t)).astype(np.float32)
        out_lowered = self._run_blocks(lim_fixed, loud_tone, block=128)
        assert self._measure_independent_true_peak_db(out_lowered[2048:]) <= -3.0 + 0.05
