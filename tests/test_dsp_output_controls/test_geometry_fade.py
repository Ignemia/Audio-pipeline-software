"""Unit tests for GeometryFadeSequencer (KD-005 duck / rebuild / restore transition ramp)."""

import numpy as np

from src.dsp_output_controls import (
    GeometryFadePhase,
    GeometryFadeSequencer,
    LevelStageConstants,
)
from tests.support.geometry_fade_test_constants import GeometryFadeTestConstants


class TestGeometryFadeSequencer:
    """Ramp shape, phase ordering, re-arm continuity, and configuration guards."""

    @staticmethod
    def c_Drain(fade: GeometryFadeSequencer, count: int) -> np.ndarray:
        """Apply count ramp samples to a unity buffer and return resulting gains."""
        try:
            buf = np.ones(count, dtype=np.float32)
            assert fade.m_apply_ramp_into(buf, count) is True
            return buf
        except Exception:
            raise
        finally:
            pass

    def test_starts_idle_at_unity_with_rate_derived_ramp_length(self) -> None:
        """Verify sequencer initializes IDLE at unity gain and computes ramp length."""
        try:
            fade = GeometryFadeSequencer(
                sample_rate=GeometryFadeTestConstants.RATE,
                fade_ms=GeometryFadeTestConstants.FADE_MS,
            )
            assert fade.m_get_phase() is GeometryFadePhase.IDLE
            assert fade.m_is_idle() is True
            assert fade.m_is_phase_complete() is False
            assert fade.m_get_fade_ms() == GeometryFadeTestConstants.FADE_MS
            assert fade.m_get_fade_samples() == GeometryFadeTestConstants.RAMP_SAMPLES
            assert fade.m_get_gain() == 1.0
            assert fade.m_get_samples_remaining() == 0
        except Exception:
            raise
        finally:
            pass

    def test_idle_ramp_application_leaves_audio_untouched(self) -> None:
        """Verify m_apply_ramp_into preserves audio untouched when IDLE."""
        try:
            fade = GeometryFadeSequencer(sample_rate=GeometryFadeTestConstants.RATE)
            buf = np.full(GeometryFadeTestConstants.RAMP_SAMPLES, 0.25, dtype=np.float32)
            expected = buf.copy()
            assert fade.m_apply_ramp_into(buf, GeometryFadeTestConstants.RAMP_SAMPLES) is True
            np.testing.assert_array_equal(buf, expected)
        except Exception:
            raise
        finally:
            pass

    def test_request_transition_ramps_down_to_an_exact_null(self) -> None:
        """Verify FADE_OUT transitions smoothly downward to exact 0.0."""
        try:
            fade = GeometryFadeSequencer(
                sample_rate=GeometryFadeTestConstants.RATE,
                fade_ms=GeometryFadeTestConstants.FADE_MS,
            )
            assert fade.m_request_transition() is GeometryFadePhase.FADE_OUT
            assert fade.m_get_phase().m_is_active() is True
            assert fade.m_get_samples_remaining() == GeometryFadeTestConstants.RAMP_SAMPLES
            gains = self.c_Drain(fade, GeometryFadeTestConstants.RAMP_SAMPLES)
            assert abs(float(gains[0]) - 1.0) <= GeometryFadeTestConstants.TOL
            assert float(gains[-1]) == 0.0
            assert bool(np.all(np.diff(gains) < 0.0)) is True
            assert fade.m_is_phase_complete() is True
            assert fade.m_get_gain() == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_restore_ramps_back_up_to_unity(self) -> None:
        """Verify FADE_IN monotonically restores gain to 1.0 and finishes IDLE."""
        try:
            fade = GeometryFadeSequencer(
                sample_rate=GeometryFadeTestConstants.RATE,
                fade_ms=GeometryFadeTestConstants.FADE_MS,
            )
            fade.m_request_transition()
            self.c_Drain(fade, GeometryFadeTestConstants.RAMP_SAMPLES)
            assert fade.m_begin_restore() is GeometryFadePhase.FADE_IN
            gains = self.c_Drain(fade, GeometryFadeTestConstants.RAMP_SAMPLES)
            assert bool(np.all(np.diff(gains) > 0.0)) is True
            assert abs(float(gains[-1]) - 1.0) <= GeometryFadeTestConstants.TOL
            assert fade.m_is_phase_complete() is True
            assert fade.m_finish() is GeometryFadePhase.IDLE
            assert fade.m_get_gain() == 1.0
        except Exception:
            raise
        finally:
            pass

    def test_partial_chunks_consume_one_continuous_ramp(self) -> None:
        """Verify partial buffer splits reproduce one continuous fade ramp."""
        try:
            fade = GeometryFadeSequencer(
                sample_rate=GeometryFadeTestConstants.RATE,
                fade_ms=GeometryFadeTestConstants.FADE_MS,
            )
            whole = GeometryFadeSequencer(
                sample_rate=GeometryFadeTestConstants.RATE,
                fade_ms=GeometryFadeTestConstants.FADE_MS,
            )
            fade.m_request_transition()
            whole.m_request_transition()
            chunked = np.concatenate(
                [
                    self.c_Drain(fade, GeometryFadeTestConstants.HALF_RAMP_SAMPLES),
                    self.c_Drain(fade, GeometryFadeTestConstants.HALF_RAMP_SAMPLES),
                ]
            )
            single = self.c_Drain(whole, GeometryFadeTestConstants.RAMP_SAMPLES)
            np.testing.assert_allclose(
                chunked, single, rtol=0.0, atol=GeometryFadeTestConstants.TOL
            )
            assert fade.m_is_phase_complete() is True
        except Exception:
            raise
        finally:
            pass

    def test_rearm_mid_restore_never_jumps_above_the_current_gain(self) -> None:
        """Verify re-triggering transition mid-FADE_IN starts from current gain level."""
        try:
            fade = GeometryFadeSequencer(
                sample_rate=GeometryFadeTestConstants.RATE,
                fade_ms=GeometryFadeTestConstants.FADE_MS,
            )
            fade.m_request_transition()
            self.c_Drain(fade, GeometryFadeTestConstants.RAMP_SAMPLES)
            fade.m_begin_restore()
            self.c_Drain(fade, GeometryFadeTestConstants.HALF_RAMP_SAMPLES)
            gain_before = fade.m_get_gain()
            assert abs(gain_before - 0.5) <= GeometryFadeTestConstants.TOL
            assert fade.m_request_transition() is GeometryFadePhase.FADE_OUT
            assert fade.m_get_samples_remaining() == GeometryFadeTestConstants.RAMP_SAMPLES
            first = self.c_Drain(fade, 1)
            assert abs(float(first[0]) - gain_before) <= GeometryFadeTestConstants.TOL
        except Exception:
            raise
        finally:
            pass

    def test_ramp_overrun_is_rejected_without_touching_audio(self) -> None:
        """Verify overrunning remaining ramp count rejects without modifying samples."""
        try:
            fade = GeometryFadeSequencer(
                sample_rate=GeometryFadeTestConstants.RATE,
                fade_ms=GeometryFadeTestConstants.FADE_MS,
            )
            fade.m_request_transition()
            self.c_Drain(fade, GeometryFadeTestConstants.HALF_RAMP_SAMPLES)
            buf = np.ones(GeometryFadeTestConstants.RAMP_SAMPLES, dtype=np.float32)
            assert fade.m_apply_ramp_into(buf, GeometryFadeTestConstants.RAMP_SAMPLES) is False
            assert bool(np.all(buf == 1.0)) is True
            assert (
                fade.m_get_samples_remaining() == GeometryFadeTestConstants.HALF_RAMP_SAMPLES
            )
        except Exception:
            raise
        finally:
            pass

    def test_configure_resizes_ramp_for_sample_rate_and_cancels_a_transition(self) -> None:
        """Verify m_configure adapts sample rate length and resets active transition."""
        try:
            fade = GeometryFadeSequencer(sample_rate=GeometryFadeTestConstants.RATE)
            fade.m_request_transition()
            assert (
                fade.m_configure(
                    sample_rate=GeometryFadeTestConstants.LOW_RATE,
                    fade_ms=GeometryFadeTestConstants.FADE_MS,
                )
                is True
            )
            assert fade.m_get_fade_samples() == GeometryFadeTestConstants.LOW_RATE_RAMP_SAMPLES
            assert fade.m_get_phase() is GeometryFadePhase.IDLE
            assert fade.m_get_gain() == 1.0
        except Exception:
            raise
        finally:
            pass

    def test_configure_clamps_below_the_researched_minimum_fade(self) -> None:
        """Verify m_configure enforces minimum geometry fade duration."""
        try:
            fade = GeometryFadeSequencer(sample_rate=GeometryFadeTestConstants.RATE)
            assert (
                fade.m_configure(sample_rate=GeometryFadeTestConstants.RATE, fade_ms=0.0)
                is True
            )
            assert fade.m_get_fade_ms() == LevelStageConstants.LIMITER_MIN_GEOMETRY_FADE_MS
            assert (
                fade.m_get_fade_samples() == GeometryFadeTestConstants.MIN_FADE_RAMP_SAMPLES
            )
        except Exception:
            raise
        finally:
            pass

    def test_configure_rejects_invalid_sample_rates(self) -> None:
        """Verify m_configure rejects non-positive or boolean sample rates."""
        try:
            fade = GeometryFadeSequencer(sample_rate=GeometryFadeTestConstants.RATE)
            assert (
                fade.m_configure(sample_rate=0, fade_ms=GeometryFadeTestConstants.FADE_MS)
                is False
            )
            assert (
                fade.m_configure(sample_rate=True, fade_ms=GeometryFadeTestConstants.FADE_MS)
                is False
            )
            assert fade.m_configure(sample_rate=-48000, fade_ms=1.0) is False
            assert fade.m_get_fade_samples() == GeometryFadeTestConstants.RAMP_SAMPLES
        except Exception:
            raise
        finally:
            pass

    def test_reset_cancels_a_running_transition(self) -> None:
        """Verify m_reset clears transition back to IDLE unity gain."""
        try:
            fade = GeometryFadeSequencer(sample_rate=GeometryFadeTestConstants.RATE)
            fade.m_request_transition()
            self.c_Drain(fade, GeometryFadeTestConstants.HALF_RAMP_SAMPLES)
            assert fade.m_reset() is True
            assert fade.m_is_idle() is True
            assert fade.m_get_samples_remaining() == 0
            assert fade.m_get_gain() == 1.0
        except Exception:
            raise
        finally:
            pass

    def test_default_construction_uses_the_limiter_fade_constant(self) -> None:
        """Verify default constructor honors LIMITER_GEOMETRY_FADE_MS."""
        try:
            fade = GeometryFadeSequencer()
            assert fade.m_get_fade_ms() == LevelStageConstants.LIMITER_GEOMETRY_FADE_MS
            assert fade.m_get_fade_samples() == round(
                LevelStageConstants.LIMITER_GEOMETRY_FADE_MS * 48000.0 / 1000.0
            )
        except Exception:
            raise
        finally:
            pass
