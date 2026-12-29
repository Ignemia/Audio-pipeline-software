"""SafetyLimiter live geometry-change (KD-005) and recorded steady-state vector tests."""

from collections.abc import Callable
from functools import partial

import numpy as np
import pytest

from src.dsp_math import DspUnitConverter
from src.dsp_output_controls import GeometryFadePhase, SafetyLimiter
from tests.support.live_geometry_constants import LiveGeometryConstants
from tests.support.true_peak_probe import TruePeakProbe
from tests.test_dsp_output_controls.utils import (
    Limiter_Make_Tone,
    Limiter_Run,
)


class TestSafetyLimiterLiveGeometry:
    """A live window rebuild must duck, rebuild at the null, and restore without overshoot."""

    @staticmethod
    def c_LoudLimiter() -> SafetyLimiter:
        """Construct default loud-limiter test instance."""
        try:
            return SafetyLimiter(
                sample_rate=LiveGeometryConstants.RATE,
                ceiling_db=LiveGeometryConstants.CEILING_DB,
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Phase(limiter: SafetyLimiter) -> GeometryFadePhase:
        """Return the phase of the limiter's geometry fade."""
        try:
            return limiter.m_get_geometry_coordinator().m_fade.m_get_phase()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_IsChanging(limiter: SafetyLimiter) -> bool:
        """Return True while a geometry change is staged or fading."""
        try:
            geometry = limiter.m_get_geometry_coordinator()
            return geometry.m_geometry_pending or geometry.m_fade.m_get_phase().m_is_active()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_WarmUp(limiter: SafetyLimiter, sig: np.ndarray) -> bool:
        """Push enough loud audio that the limiter is deep in gain reduction."""
        try:
            fix = LiveGeometryConstants
            for pos in range(0, fix.CHANGE_AT, fix.BLOCK):
                cnt = min(fix.BLOCK, sig.shape[0] - pos)
                limiter.m_process_inplace(sig[pos : pos + cnt].copy(), cnt)
            return limiter.m_is_limiting()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_AssertHoldsCeiling(out: np.ndarray) -> bool:
        """Assert the limiter and an independent probe never exceeds the configured ceiling."""
        try:
            fix = LiveGeometryConstants
            assert TruePeakProbe.s_AssertCeiling(out, fix.CEILING_DB, fix.TOLERANCE_DB)
            assert np.isfinite(out).all()
            return True
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_AssertComesBack(
        cls, out: np.ndarray, sig: np.ndarray, change: Callable[[SafetyLimiter], object]
    ) -> bool:
        """After the duck the tone is as loud as with these times from the start, at the ceiling."""
        try:
            fix = LiveGeometryConstants
            fresh = Limiter_Run(cls.c_LoudLimiter(), sig, 0, change, fix.BLOCK)
            tail = slice(-fix.CHANGE_AT, None)
            levels = [
                DspUnitConverter.s_LinearToDb(float(np.sqrt(np.mean(np.square(one[tail])))))
                for one in (out, fresh)
            ]
            assert abs(levels[0] - levels[1]) <= fix.LEVEL_TOLERANCE_DB, levels
            assert TruePeakProbe.s_Db(out[tail]) >= fix.CEILING_DB - fix.PEAK_SHORTFALL_DB
            return True
        except Exception:
            raise
        finally:
            pass

    def test_live_lookahead_change_holds_the_ceiling(self) -> None:
        """Verify live lookahead rebuilds never overshoot ceiling across sweep."""
        try:
            fix = LiveGeometryConstants
            for freq in fix.SWEEP_FREQUENCIES_HZ:
                for target in fix.SWEEP_LOOKAHEAD_MS:
                    limiter = self.c_LoudLimiter()
                    sig = Limiter_Make_Tone(freq)
                    change = partial(SafetyLimiter.m_set_lookahead_ms, value=target)
                    out = Limiter_Run(limiter, sig, fix.CHANGE_AT, change, fix.BLOCK)
                    assert limiter.m_get_geometry_coordinator().m_lookahead_ms == target
                    assert self.c_AssertHoldsCeiling(out) is True
                    assert self.c_AssertComesBack(out, sig, change)
        except Exception:
            raise
        finally:
            pass

    def test_live_reaction_mode_timing_change_holds_the_ceiling(self) -> None:
        """Verify simultaneous release/lookahead/hold rebuild holds ceiling."""
        try:
            fix = LiveGeometryConstants

            def Limiter_To_Smooth(lim: SafetyLimiter) -> bool:
                """Configure smooth limiter timing parameters."""
                try:
                    assert lim.m_set_release_ms(fix.SMOOTH_RELEASE_MS).m_is_ok()
                    assert lim.m_set_lookahead_ms(fix.SMOOTH_LOOKAHEAD_MS).m_is_ok()
                    return lim.m_set_hold_ms(fix.SMOOTH_HOLD_MS).m_is_ok()
                except Exception:
                    raise
                finally:
                    pass

            for freq in fix.SWEEP_FREQUENCIES_HZ:
                limiter = self.c_LoudLimiter()
                sig = Limiter_Make_Tone(freq)
                out = Limiter_Run(limiter, sig, fix.CHANGE_AT, Limiter_To_Smooth, fix.BLOCK)
                assert self.c_AssertHoldsCeiling(out) is True
                assert self.c_AssertComesBack(out, sig, Limiter_To_Smooth)
                assert limiter.m_get_latency_samples() == fix.SMOOTH_LATENCY_SAMPLES
        except Exception:
            raise
        finally:
            pass

    def test_live_hold_and_wide_lookahead_change_hold_the_ceiling(self) -> None:
        """Verify wide hold and lookahead transitions maintain ceiling."""
        try:
            fix = LiveGeometryConstants
            changes: tuple[tuple[str, Callable[[SafetyLimiter], object]], ...] = (
                ("hold", lambda lim: lim.m_set_hold_ms(fix.LONG_HOLD_MS)),
                ("lookahead", lambda lim: lim.m_set_lookahead_ms(fix.WIDE_LOOKAHEAD_MS)),
            )
            for freq in fix.SWEEP_FREQUENCIES_HZ:
                for name, change in changes:
                    sig = Limiter_Make_Tone(freq)
                    out = Limiter_Run(self.c_LoudLimiter(), sig, fix.CHANGE_AT, change, fix.BLOCK)
                    assert TruePeakProbe.s_AssertCeiling(out, fix.CEILING_DB, fix.TOLERANCE_DB), (
                        name,
                        freq,
                    )
                    assert self.c_AssertComesBack(out, sig, change), (name, freq)
        except Exception:
            raise
        finally:
            pass

    def test_geometry_change_is_staged_until_the_fade_out_null(self) -> None:
        """Verify FADE_OUT -> REFILL -> IDLE state sequence on live lookahead change."""
        try:
            limiter = self.c_LoudLimiter()
            sig = Limiter_Make_Tone(1000.0)
            assert self.c_WarmUp(limiter, sig) is True
            assert self.c_IsChanging(limiter) is False
            assert limiter.m_get_latency_samples() == LiveGeometryConstants.FAST_LATENCY_SAMPLES

            assert limiter.m_set_lookahead_ms(
                LiveGeometryConstants.SMOOTH_LOOKAHEAD_MS
            ).m_is_ok()
            geometry = limiter.m_get_geometry_coordinator()
            assert geometry.m_lookahead_ms == LiveGeometryConstants.SMOOTH_LOOKAHEAD_MS
            assert self.c_IsChanging(limiter) is True
            assert self.c_Phase(limiter) is GeometryFadePhase.FADE_OUT
            assert limiter.m_get_latency_samples() == LiveGeometryConstants.FAST_LATENCY_SAMPLES

            block = np.zeros(LiveGeometryConstants.BLOCK, dtype=np.float32)
            assert limiter.m_process_inplace(block, LiveGeometryConstants.BLOCK) is True
            assert self.c_Phase(limiter) is GeometryFadePhase.REFILL

            assert limiter.m_process_inplace(block, LiveGeometryConstants.BLOCK) is True
            assert limiter.m_process_inplace(block, LiveGeometryConstants.BLOCK) is True
            assert self.c_Phase(limiter) is GeometryFadePhase.IDLE
            assert self.c_IsChanging(limiter) is False
            assert limiter.m_get_latency_samples() == LiveGeometryConstants.SMOOTH_LATENCY_SAMPLES
        except Exception:
            raise
        finally:
            pass

    def test_no_op_geometry_change_never_ducks_the_output(self) -> None:
        """Verify echoing unchanged geometry parameters is bit-identical and never ducks."""
        try:
            fix = LiveGeometryConstants
            sig = Limiter_Make_Tone(3000.0)
            reference = Limiter_Run(
                self.c_LoudLimiter(),
                sig,
                fix.CHANGE_AT,
                None,
                fix.BLOCK,
            )

            def Limiter_Echo_Current(lim: SafetyLimiter) -> bool:
                """Re-apply unchanged lookahead, hold, and true-peak flags."""
                try:
                    geometry = lim.m_get_geometry_coordinator()
                    assert lim.m_set_lookahead_ms(geometry.m_lookahead_ms).m_is_ok()
                    assert lim.m_set_hold_ms(geometry.m_hold_ms).m_is_ok()
                    return lim.m_set_true_peak(geometry.m_true_peak).m_is_ok()
                except Exception:
                    raise
                finally:
                    pass

            echoed_limiter = self.c_LoudLimiter()
            echoed = Limiter_Run(
                echoed_limiter,
                sig,
                fix.CHANGE_AT,
                Limiter_Echo_Current,
                fix.BLOCK,
            )
            np.testing.assert_array_equal(reference, echoed)
            assert self.c_IsChanging(echoed_limiter) is False
        except Exception:
            raise
        finally:
            pass

    def test_transition_is_sample_exact_across_block_sizes(self) -> None:
        """Verify 64- vs 512-sample blocks align transitions sample-identically."""
        try:
            sig = Limiter_Make_Tone(3000.0)
            at = LiveGeometryConstants.BLOCK_ALIGNED_CHANGE_AT
            small = Limiter_Run(
                self.c_LoudLimiter(),
                sig,
                at,
                lambda lim: lim.m_set_lookahead_ms(LiveGeometryConstants.SMOOTH_LOOKAHEAD_MS),
                LiveGeometryConstants.SMALL_BLOCK,
            )
            large = Limiter_Run(
                self.c_LoudLimiter(),
                sig,
                at,
                lambda lim: lim.m_set_lookahead_ms(LiveGeometryConstants.SMOOTH_LOOKAHEAD_MS),
                LiveGeometryConstants.LARGE_BLOCK,
            )
            np.testing.assert_array_equal(small, large)
            assert TruePeakProbe.s_AssertCeiling(
                large, LiveGeometryConstants.CEILING_DB, LiveGeometryConstants.TOLERANCE_DB
            )
        except Exception:
            raise
        finally:
            pass

    def test_true_peak_toggle_mid_stream_stages_the_detector_switch(self) -> None:
        """Verify true_peak flag toggle stages detector change until transition null."""
        try:
            limiter = self.c_LoudLimiter()
            sig = Limiter_Make_Tone(3000.0)
            assert self.c_WarmUp(limiter, sig) is True
            assert limiter.m_set_true_peak(False).m_is_ok()
            assert limiter.m_get_geometry_coordinator().m_true_peak is False
            assert limiter.m_get_geometry_coordinator().m_active_true_peak is True
            assert limiter.m_get_latency_samples() == LiveGeometryConstants.FAST_LATENCY_SAMPLES
            for _ in range(4):
                block = np.zeros(LiveGeometryConstants.BLOCK, dtype=np.float32)
                assert limiter.m_process_inplace(block, LiveGeometryConstants.BLOCK) is True
            assert limiter.m_get_geometry_coordinator().m_active_true_peak is False
            assert (
                limiter.m_get_latency_samples()
                == LiveGeometryConstants.SAMPLE_PEAK_LATENCY_SAMPLES
            )
        except Exception:
            raise
        finally:
            pass

    def test_reset_applies_staged_geometry_and_cancels_the_transition(self) -> None:
        """Verify m_reset snaps active geometry to staged targets immediately."""
        try:
            limiter = self.c_LoudLimiter()
            sig = Limiter_Make_Tone(1000.0)
            assert self.c_WarmUp(limiter, sig) is True
            assert limiter.m_set_lookahead_ms(
                LiveGeometryConstants.SMOOTH_LOOKAHEAD_MS
            ).m_is_ok()
            assert self.c_IsChanging(limiter) is True
            assert limiter.m_reset() is True
            assert self.c_Phase(limiter) is GeometryFadePhase.IDLE
            assert self.c_IsChanging(limiter) is False
            assert limiter.m_get_latency_samples() == LiveGeometryConstants.SMOOTH_LATENCY_SAMPLES
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_GoldenLimiter() -> SafetyLimiter:
        """Construct reference golden-configured SafetyLimiter."""
        try:
            fix = LiveGeometryConstants
            return SafetyLimiter(
                sample_rate=fix.RATE,
                ceiling_db=fix.CEILING_DB,
                release_ms=fix.GOLDEN_RELEASE_MS,
                lookahead_ms=fix.GOLDEN_LOOKAHEAD_MS,
                hold_ms=fix.GOLDEN_HOLD_MS,
            )
        except Exception:
            raise
        finally:
            pass

    def __m_assert_matches_recorded_vector(
        self,
        freq: float,
        max_abs: float,
        total: float,
        gain_reduction_db: float,
        head: tuple,
        tail: tuple,
    ) -> bool:
        """Compare a no-reconfigure run against the recorded pre-fix vector."""
        try:
            fix = LiveGeometryConstants
            sig = Limiter_Make_Tone(freq, fix.GOLDEN_SECONDS)
            limiter = self.c_GoldenLimiter()
            out = Limiter_Run(limiter, sig, 0, None, fix.BLOCK)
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
            assert (
                abs(limiter.m_get_last_gain_reduction_db() - gain_reduction_db)
                <= fix.GOLDEN_GR_ATOL
            )
            again = Limiter_Run(self.c_GoldenLimiter(), sig, 0, None, fix.BLOCK)
            np.testing.assert_array_equal(out, again)
            return True
        except Exception:
            raise
        finally:
            pass

    def test_steady_state_reproduces_the_recorded_pre_fade_vector(self) -> None:
        """Verify KD-005 fade logic leaves steady-state limiting sample-identical."""
        try:
            fix = LiveGeometryConstants
            assert (
                self.__m_assert_matches_recorded_vector(
                    1000.0,
                    fix.GOLDEN_1K_MAX_ABS,
                    fix.GOLDEN_1K_SUM,
                    fix.GOLDEN_1K_GAIN_REDUCTION_DB,
                    fix.GOLDEN_1K_HEAD,
                    fix.GOLDEN_1K_TAIL,
                )
                is True
            )
            assert (
                self.__m_assert_matches_recorded_vector(
                    3000.0,
                    fix.GOLDEN_3K_MAX_ABS,
                    fix.GOLDEN_3K_SUM,
                    fix.GOLDEN_3K_GAIN_REDUCTION_DB,
                    fix.GOLDEN_3K_HEAD,
                    fix.GOLDEN_3K_TAIL,
                )
                is True
            )
        except Exception:
            raise
        finally:
            pass

    def test_a_fade_that_does_not_advance_ends_the_block(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The limiter reports the failure instead of waiting for the next phase for ever."""
        try:
            limiter = self.c_LoudLimiter()
            sig = Limiter_Make_Tone(1000.0)
            assert self.c_WarmUp(limiter, sig)
            assert limiter.m_set_lookahead_ms(3.0).m_is_ok()
            geometry = limiter.m_get_geometry_coordinator()
            advance = geometry.m_advance_phase
            refusals = [False, False, False]  # few, so that a limiter that repeats comes back
            monkeypatch.setattr(
                geometry,
                "m_advance_phase",
                lambda: refusals.pop() if refusals else advance(),
            )
            assert limiter.m_process_inplace(sig[:4096].copy(), 4096) is False
        except Exception:
            raise
        finally:
            pass
