"""LimiterGeometryCoordinator: window sizes, latency and the live change sequence."""

import numpy as np
import pytest

from src.dsp_math import TruePeakOversampler
from src.dsp_output_controls import GeometryFadePhase, LimiterGeometryCoordinator

RATE = 48000
SPAN = 72  # 1.5 ms
HOLD = 24  # 0.5 ms


class TestLimiterGeometryCoordinator:
    """1.5 ms look-ahead and 0.5 ms hold at 48 kHz."""

    @staticmethod
    def c_Coordinator(true_peak: bool = True) -> LimiterGeometryCoordinator:
        """Build a coordinator whose windows match its settings."""
        try:
            geometry = LimiterGeometryCoordinator(RATE, 1.5, 0.5, true_peak, 256)
            assert geometry.m_configure(RATE)
            return geometry
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_RunningCoordinator(cls) -> LimiterGeometryCoordinator:
        """Build a coordinator that has seen its first block."""
        try:
            geometry = cls.c_Coordinator()
            assert geometry.m_apply_fade_into(np.zeros(1, dtype=np.float32), 1)
            return geometry
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("true_peak", "group"), [(True, TruePeakOversampler.GROUP_DELAY_SAMPLES), (False, 0)]
    )
    def test_windows_and_latency_follow_the_settings(self, true_peak: bool, group: int) -> None:
        """The window covers look-ahead and hold; true peak adds its group delay."""
        try:
            geometry = self.c_Coordinator(true_peak)
            assert geometry.m_span_samples == SPAN
            assert geometry.m_min_window_len == SPAN + 1 + HOLD
            assert geometry.m_get_latency_samples() == SPAN + group
            assert geometry.m_stage_hold_ms(0.0)
            minimum = 4 if true_peak else 1
            assert geometry.m_compute_min_len() == SPAN + 1 + minimum
        except Exception:
            raise
        finally:
            pass

    def test_a_cold_change_applies_at_once(self) -> None:
        """Before the first block there is nothing to fade."""
        try:
            geometry = self.c_Coordinator()
            assert geometry.m_stage_lookahead_ms(2.0)
            assert geometry.m_span_samples == 96 and geometry.m_fade.m_is_idle()
            assert not geometry.m_geometry_pending
        except Exception:
            raise
        finally:
            pass

    def test_a_live_change_waits_for_the_fade(self) -> None:
        """Fade out, rebuild at the null, refill for the new latency, fade in, idle."""
        try:
            geometry = self.c_RunningCoordinator()
            assert geometry.m_stage_lookahead_ms(1.5)
            assert geometry.m_fade.m_is_idle()  # nothing changed, so no fade
            assert geometry.m_stage_lookahead_ms(2.0)
            assert geometry.m_geometry_pending and geometry.m_span_samples == SPAN
            assert geometry.m_fade.m_get_phase() is GeometryFadePhase.FADE_OUT
            assert geometry.m_advance_phase()
            assert geometry.m_span_samples == 96 and not geometry.m_geometry_pending
            assert geometry.m_fade.m_get_phase() is GeometryFadePhase.REFILL
            assert geometry.m_fade.m_get_samples_remaining() == geometry.m_get_latency_samples()
            assert geometry.m_advance_phase()
            assert geometry.m_fade.m_get_phase() is GeometryFadePhase.FADE_IN
            assert geometry.m_advance_phase()
            assert geometry.m_fade.m_is_idle()
        except Exception:
            raise
        finally:
            pass

    def test_reset_cancels_the_change(self) -> None:
        """A reset drops the fade and takes over the staged settings."""
        try:
            geometry = self.c_RunningCoordinator()
            assert geometry.m_stage_lookahead_ms(2.0)
            assert geometry.m_reset()
            assert geometry.m_fade.m_is_idle() and not geometry.m_geometry_pending
            assert geometry.m_span_samples == 96
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_rebuild_is_reported(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Old windows with a new delay would let peaks through."""
        try:
            geometry = self.c_RunningCoordinator()
            assert geometry.m_stage_lookahead_ms(2.0)
            monkeypatch.setattr(geometry, "m_reconfigure_windows", lambda: False)
            assert not geometry.m_advance_phase()
        except Exception:
            raise
        finally:
            pass
