"""SpeechProbabilitySmoother: per-hop one-pole, alpha = 1 - exp(-hop/tau) (plan G1)."""

import math

from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K


class TestSpeechProbabilitySmoother:
    """Step response, bypass, reset and finite-input guard."""

    def test_step_response_matches_one_pole_within_five_percent(self) -> None:
        """After tau/hop steps the response is 1 - e^-1 of the step (+-5 %)."""
        try:
            cls = M13PlanLoader.s_Require(K.MODULE_NODES, "SpeechProbabilitySmoother")
            sm = cls()
            assert sm.m_configure(smooth_ms=64.0, hop_ms=32.0)
            sm.m_reset(0.0)
            y = 0.0
            for _ in range(2):
                y = sm.m_step(1.0)
            assert abs(y - (1.0 - math.exp(-2 * 32.0 / 64.0))) <= 0.05
        except Exception:
            raise
        finally:
            pass

    def test_zero_smoothing_is_passthrough_and_reset_sets_state(self) -> None:
        """smoothMs = 0 returns the raw value; m_reset(p0) restarts from p0."""
        try:
            cls = M13PlanLoader.s_Require(K.MODULE_NODES, "SpeechProbabilitySmoother")
            sm = cls()
            assert sm.m_configure(smooth_ms=0.0, hop_ms=32.0)
            assert sm.m_step(0.7) == 0.7
            assert sm.m_configure(smooth_ms=100.0, hop_ms=32.0) and sm.m_reset(0.9)
            assert abs(sm.m_step(0.9) - 0.9) < 1e-6
        except Exception:
            raise
        finally:
            pass

    def test_nan_input_does_not_poison_state(self) -> None:
        """A NaN raw probability keeps the previous smoothed value finite."""
        try:
            cls = M13PlanLoader.s_Require(K.MODULE_NODES, "SpeechProbabilitySmoother")
            sm = cls()
            sm.m_configure(smooth_ms=20.0, hop_ms=32.0)
            sm.m_reset(0.3)
            out = sm.m_step(float("nan"))
            assert math.isfinite(out) and 0.0 <= out <= 1.0
            assert math.isfinite(sm.m_step(0.5))
        except Exception:
            raise
        finally:
            pass
