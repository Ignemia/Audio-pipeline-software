"""Fail policy, NaN guard, not-ready runner and recovery (decision D3, plan G8)."""

import numpy as np

from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

BASE = {
    K.KEY_PRESET: K.PRESET_CUSTOM,
    K.KEY_ONSET: 0.0,
    K.KEY_HANGOVER: 0.0,
    K.KEY_MIN_HOLD: 0.0,
    K.KEY_SMOOTH: 0.0,
    K.KEY_LOOKAHEAD: 40,
}


class TestSpeechGateFault:
    """FAIL_OPEN passes audio with a visible fault; FAIL_CLOSED is silent."""

    def test_runner_exception_fail_open_passes_audio_and_flags_fault(self) -> None:
        """Runner raising at hop 30 -> audio still flows, vad_fault True, process() never raises."""
        try:
            runner = ScriptedVadRunner(H.s_Flat(400, 0.02), K.HOP_20MS, fail_at_hop=30)
            node = H.s_Make(runner, {**BASE, K.KEY_FAIL_POLICY: K.POLICY_OPEN})
            out = H.s_Run(node, H.s_Tone(2.0))
            assert np.isfinite(out).all()
            assert float(np.sqrt(np.mean(out[-K.RATE // 2 :] ** 2))) > 0.15
            assert H.s_Metric(node, K.TEL_FAULT) in (True, 1)
        except Exception:
            raise
        finally:
            pass

    def test_runner_exception_fail_closed_is_silent(self) -> None:
        """FAIL_CLOSED forces the floor gain while faulted."""
        try:
            runner = ScriptedVadRunner(H.s_Flat(400, 0.95), K.HOP_20MS, fail_at_hop=30)
            node = H.s_Make(runner, {**BASE, K.KEY_FAIL_POLICY: K.POLICY_CLOSED})
            out = H.s_Run(node, H.s_Tone(2.0))
            assert float(np.max(np.abs(out[-K.RATE // 2 :]))) < 1e-3
            assert H.s_Metric(node, K.TEL_FAULT) in (True, 1)
        except Exception:
            raise
        finally:
            pass

    def test_not_ready_runner_reports_model_not_loaded(self) -> None:
        """A runner that is not ready -> model_loaded False and fail-open audio."""
        try:
            runner = ScriptedVadRunner(H.s_Flat(400, 0.02), K.HOP_20MS, ready=False)
            node = H.s_Make(runner, BASE)
            out = H.s_Run(node, H.s_Tone(1.0))
            assert H.s_Metric(node, K.TEL_MODEL_LOADED) in (False, 0)
            assert float(np.sqrt(np.mean(out[-K.RATE // 4 :] ** 2))) > 0.15
        except Exception:
            raise
        finally:
            pass

    def test_nan_probability_never_opens_gate_or_raises(self) -> None:
        """NaN P(speech) is clamped; a closed gate stays closed."""
        try:
            runner = ScriptedVadRunner(H.s_Flat(400, 0.02), K.HOP_20MS, nan_at_hop=20)
            node = H.s_Make(runner, BASE)
            out = H.s_Run(node, H.s_Tone(1.5))
            assert np.isfinite(out).all()
            assert float(np.max(np.abs(out[-K.RATE // 2 :]))) < 1e-3
        except Exception:
            raise
        finally:
            pass

    def test_recovery_after_reset_clears_fault(self) -> None:
        """Once the runner is healthy again, m_reset clears the fault and gating resumes."""
        try:
            runner = ScriptedVadRunner(H.s_Flat(400, 0.95), K.HOP_20MS, fail_at_hop=10)
            node = H.s_Make(runner, BASE)
            H.s_Run(node, H.s_Tone(0.5))
            assert H.s_Metric(node, K.TEL_FAULT) in (True, 1)
            runner.m_fail_at_hop = -1
            runner.m_speech = H.s_Flat(400, 0.02)  # only a working gate closes on this
            assert node.m_reset()
            out = H.s_Run(node, H.s_Tone(1.0))
            assert H.s_Metric(node, K.TEL_FAULT) in (False, 0)
            assert float(np.max(np.abs(out[-K.RATE // 2 :]))) < 1e-3
        except Exception:
            raise
        finally:
            pass
