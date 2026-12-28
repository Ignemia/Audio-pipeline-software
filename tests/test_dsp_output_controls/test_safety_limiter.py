"""Unit tests for SafetyLimiter brickwall overshoot protection, passband, and PDR."""

import math

import numpy as np
import pytest

from src.dsp_math import DspUnitConverter
from src.dsp_output_controls import ILevelStage, SafetyLimiter, SafetyLimiterConstants
from tests.support import SampleAudio
from tests.test_dsp_output_controls.utils import Limiter_True_Peak_Db


class TestSafetyLimiter:
    """Zero-overshoot brickwall proof, passband transparency, validation, and invariance."""

    RATE: int = 48000

    @staticmethod
    def c_RunBlocks(limiter: SafetyLimiter, sig: np.ndarray, block: int = 128) -> np.ndarray:
        """Feed sig through SafetyLimiter block-by-block and return output copy."""
        try:
            out = sig.astype(np.float32).copy()
            for pos in range(0, out.shape[0], block):
                cnt = min(block, out.shape[0] - pos)
                assert limiter.m_process_inplace(out[pos : pos + cnt], cnt) is True
            return out
        except Exception:
            raise
        finally:
            pass

    def test_implements_ilevel_stage_and_defaults(self) -> None:
        """Verify SafetyLimiter implements ILevelStage with expected default timings."""
        try:
            limiter = SafetyLimiter(sample_rate=self.RATE)
            assert isinstance(limiter, ILevelStage)
            assert limiter.m_get_ceiling_db() == -1.0
            assert SafetyLimiterConstants.DEFAULT_RELEASE_MS == 35.0
            geometry = limiter.m_get_geometry_coordinator()
            assert geometry.m_lookahead_ms == 1.5
            assert geometry.m_hold_ms == 0.5
            assert limiter.m_get_true_peak() is True
            assert limiter.m_get_auto_release() is True
            assert limiter.m_get_latency_samples() == 78
        except Exception:
            raise
        finally:
            pass

    def test_a_refused_start_value_leaves_the_default_in_force(self) -> None:
        """Out-of-range start values never reach the windows: same sound as the defaults."""
        try:
            signal = np.zeros(2048, dtype=np.float32)
            signal[200] = 4.0
            signal[260:1200] = 0.5
            plain = SafetyLimiter(sample_rate=self.RATE)
            refused = SafetyLimiter(sample_rate=self.RATE, lookahead_ms=99.0, hold_ms=99.0)
            geometry = refused.m_get_geometry_coordinator()
            assert geometry.m_lookahead_ms == SafetyLimiterConstants.DEFAULT_LOOKAHEAD_MS
            assert geometry.m_hold_ms == SafetyLimiterConstants.DEFAULT_HOLD_MS
            np.testing.assert_array_equal(
                self.c_RunBlocks(refused, signal), self.c_RunBlocks(plain, signal)
            )
        except Exception:
            raise
        finally:
            pass

    def test_zero_overshoot_on_impulse_nyquist_and_12khz_isp(self) -> None:
        """Verify True-Peak holds below ceiling across impulse, Nyquist, and 12 kHz ISP."""
        try:
            ceiling_db = -1.0
            tol_db = 0.02

            impulse = np.zeros(1024, dtype=np.float32)
            impulse[200] = 4.0
            lim_imp = SafetyLimiter(sample_rate=self.RATE, ceiling_db=ceiling_db)
            out_imp = self.c_RunBlocks(lim_imp, impulse)
            assert np.isfinite(out_imp).all()
            assert (
                DspUnitConverter.s_LinearToDb(float(np.max(np.abs(out_imp))))
                <= ceiling_db + tol_db
            )
            assert Limiter_True_Peak_Db(out_imp) <= ceiling_db + tol_db

            nyq = np.array([4.0 if i % 2 == 0 else -4.0 for i in range(2048)], dtype=np.float32)
            lim_nyq = SafetyLimiter(sample_rate=self.RATE, ceiling_db=ceiling_db)
            out_nyq = self.c_RunBlocks(lim_nyq, nyq)
            assert (
                DspUnitConverter.s_LinearToDb(float(np.max(np.abs(out_nyq))))
                <= ceiling_db + tol_db
            )
            assert Limiter_True_Peak_Db(out_nyq) <= ceiling_db + tol_db

            idx = np.arange(4800, dtype=np.float64)
            isp = (2.0 * np.sin(2.0 * math.pi * 0.25 * idx + math.pi / 4.0)).astype(np.float32)
            lim_isp = SafetyLimiter(sample_rate=self.RATE, ceiling_db=ceiling_db)
            out_isp = self.c_RunBlocks(lim_isp, isp)
            assert Limiter_True_Peak_Db(out_isp) <= ceiling_db + tol_db
            assert lim_isp.m_is_limiting() is True
        except Exception:
            raise
        finally:
            pass

    def test_real_vocal_plus_18db_boost_and_block_split_invariance(self) -> None:
        """Verify 64 vs 128 sample splitting invariance and ceiling hold on real audio."""
        try:
            clip = SampleAudio.s_Seconds(3.0, offset_s=2.0)
            boosted = (clip * DspUnitConverter.s_DbToLinear(18.0)).astype(np.float32)
            lim_64 = SafetyLimiter(sample_rate=self.RATE, ceiling_db=-1.0)
            lim_128 = SafetyLimiter(sample_rate=self.RATE, ceiling_db=-1.0)
            out_64 = self.c_RunBlocks(lim_64, boosted, block=64)
            out_128 = self.c_RunBlocks(lim_128, boosted, block=128)
            assert np.isfinite(out_64).all()
            np.testing.assert_allclose(out_64, out_128, atol=1e-6, rtol=0.0)
            assert Limiter_True_Peak_Db(out_128) <= -1.0 + 0.02
            assert (
                DspUnitConverter.s_LinearToDb(float(np.max(np.abs(out_128)))) <= -1.0 + 0.02
            )
        except Exception:
            raise
        finally:
            pass

    def test_transparent_passband_below_ceiling_after_latency(self) -> None:
        """Verify sub-ceiling signals pass sample-identically delayed by lookahead."""
        try:
            limiter = SafetyLimiter(sample_rate=self.RATE, ceiling_db=-1.0)
            lat = limiter.m_get_latency_samples()
            t = np.arange(4096, dtype=np.float64) / float(self.RATE)
            quiet = (0.25 * np.sin(2.0 * math.pi * 1000.0 * t)).astype(np.float32)
            out = self.c_RunBlocks(limiter, quiet, block=128)
            np.testing.assert_allclose(out[lat:], quiet[:-lat], atol=1e-6)
            assert limiter.m_get_last_gain_reduction_db() == 0.0
            assert limiter.m_is_limiting() is False
        except Exception:
            raise
        finally:
            pass

    def test_sample_peak_mode_validation_and_non_finite_scrub(self) -> None:
        """Verify validation guards and scrubbing of non-finite samples."""
        try:
            limiter = SafetyLimiter(sample_rate=self.RATE, true_peak=False, auto_release=False)
            assert limiter.m_get_latency_samples() == 72
            assert limiter.m_set_ceiling_db(True).m_is_err()
            assert limiter.m_set_ceiling_db(-15.0).m_is_err()
            assert limiter.m_set_release_ms(2.0).m_is_err()
            assert limiter.m_set_lookahead_ms(0.1).m_is_err()
            assert limiter.m_set_hold_ms(10.0).m_is_err()
            assert limiter.m_set_true_peak("yes").m_is_err()
            assert limiter.m_set_auto_release(1).m_is_err()
            assert limiter.m_configure(0) is False

            dirty = np.array(
                [0.0, float("nan"), float("inf"), -float("inf"), 2.0] + [0.0] * 123,
                dtype=np.float32,
            )
            assert limiter.m_process_inplace(dirty, 128) is True
            assert np.isfinite(dirty).all()
            assert float(np.max(np.abs(dirty))) <= DspUnitConverter.s_DbToLinear(-1.0) + 1e-3
        except Exception:
            raise
        finally:
            pass

    def test_ceiling_holds_far_above_full_scale(self) -> None:
        """A block at +60 dBFS (stacked input gains) still leaves at or below the ceiling."""
        try:
            limiter = SafetyLimiter(sample_rate=self.RATE, ceiling_db=-1.0)
            loud = np.full(4800, DspUnitConverter.s_DbToLinear(60.0), dtype=np.float32)
            out = self.c_RunBlocks(limiter, loud, block=128)
            assert float(np.max(np.abs(out))) <= DspUnitConverter.s_DbToLinear(-1.0) + 1e-3
        except Exception:
            raise
        finally:
            pass

    def test_dual_stage_pdr_recovers_faster_on_short_spike_than_sustained_burst(self) -> None:
        """Verify dual-stage release recovers faster after short spikes than sustained load."""
        try:
            amp = DspUnitConverter.s_DbToLinear(12.0)
            tail_samples = 4800
            short_burst = np.concatenate(
                [np.full(144, amp, dtype=np.float32), np.zeros(tail_samples, dtype=np.float32)]
            )
            sustained_burst = np.concatenate(
                [
                    np.full(24000, amp, dtype=np.float32),
                    np.zeros(tail_samples, dtype=np.float32),
                ]
            )

            lim_short = SafetyLimiter(
                sample_rate=self.RATE, ceiling_db=-1.0, release_ms=35.0, auto_release=True
            )
            self.c_RunBlocks(lim_short, short_burst, block=128)
            gr_after_short = lim_short.m_get_last_gain_reduction_db()

            lim_long = SafetyLimiter(
                sample_rate=self.RATE, ceiling_db=-1.0, release_ms=35.0, auto_release=True
            )
            self.c_RunBlocks(lim_long, sustained_burst, block=128)
            gr_after_sustained = lim_long.m_get_last_gain_reduction_db()

            lim_fixed = SafetyLimiter(
                sample_rate=self.RATE, ceiling_db=-1.0, release_ms=35.0, auto_release=False
            )
            self.c_RunBlocks(lim_fixed, sustained_burst, block=128)
            gr_fixed_rel = lim_fixed.m_get_last_gain_reduction_db()

            assert abs(gr_after_short) < abs(gr_after_sustained)
            assert abs(gr_fixed_rel) < abs(gr_after_sustained)

            assert lim_fixed.m_set_ceiling_db(-3.0).m_is_ok()
            t = np.arange(4096, dtype=np.float64) / float(self.RATE)
            loud_tone = (amp * np.sin(2.0 * math.pi * 1000.0 * t)).astype(np.float32)
            out_lowered = self.c_RunBlocks(lim_fixed, loud_tone, block=128)
            assert Limiter_True_Peak_Db(out_lowered[2048:]) <= -3.0 + 0.05
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("rate", "latency"), [(44100, 72), (96000, 150), (192000, 294)])
    def test_ceiling_latency_and_release_time_at_other_rates(
        self, rate: int, latency: int
    ) -> None:
        """Look-ahead and release are times: their sample counts follow the rate."""
        try:
            limiter = SafetyLimiter(
                sample_rate=rate, ceiling_db=-1.0, release_ms=35.0, auto_release=False
            )
            assert limiter.m_get_latency_samples() == latency
            turns = 2.0 * math.pi * 3000.0 * np.arange(rate // 10) / rate
            burst_end = turns.shape[0]
            signal = np.concatenate(
                [(4.0 * np.sin(turns)).astype(np.float32), np.full(rate // 4, 0.1, np.float32)]
            )
            out = self.c_RunBlocks(limiter, signal)
            assert float(np.max(np.abs(out))) <= DspUnitConverter.s_DbToLinear(-1.0 + 0.02)
            assert Limiter_True_Peak_Db(out) <= -1.0 + 0.05
            # On the quiet tail the output is the delayed input times the recovering gain.
            gain_db = 20.0 * np.log10(out[burst_end + latency :].astype(np.float64) / 0.1)
            held_db = float(gain_db[0])
            assert abs(held_db - (-1.0 - 20.0 * math.log10(4.0))) < 0.2
            half = int(np.argmax(gain_db > held_db / 2.0))
            eighth = int(np.argmax(gain_db > held_db / 8.0))
            seconds = (eighth - half) / rate
            assert abs(seconds - 0.035 * math.log(4.0)) < 0.001

            quiet = (0.25 * np.sin(turns)).astype(np.float32)
            assert limiter.m_reset()
            passed = self.c_RunBlocks(limiter, quiet)
            np.testing.assert_allclose(passed[latency:], quiet[:-latency], atol=1e-6)
        except Exception:
            raise
        finally:
            pass
