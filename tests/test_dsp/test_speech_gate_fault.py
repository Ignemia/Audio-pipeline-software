"""Fail policy, NaN guard, not-ready runner and recovery (decision D3, plan G8)."""

from typing import Any

import numpy as np
import pytest

from src.dsp_core import DspEventCode, DspLog
from src.dsp_math import FftEngine, OnePoleSmoother, ResampledHopSource
from src.dsp_nodes.speech_gate import (
    HeuristicVadRunner,
    SpeechDecisionEngine,
    SpeechGateStateMachine,
    VadInferenceWorker,
)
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

    def test_one_block_longer_than_the_stall_time_is_no_fault(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A block of 512 ms has no decision yet; a second one without any is a stall."""
        try:
            runner = ScriptedVadRunner(H.s_Flat(10, 0.02), K.HOP_20MS)
            node = H.s_Make(runner, BASE, rate=16000)
            H.s_UseWorkerWithoutThread(monkeypatch, node)
            block = np.zeros(8192, dtype=np.float32)
            node.m_process(block)
            assert not H.s_Metric(node, K.TEL_FAULT)
            node.m_process(block)
            assert H.s_Metric(node, K.TEL_FAULT)
        except Exception:
            raise
        finally:
            pass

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

    @pytest.mark.expects_node_faults
    @pytest.mark.parametrize("mode", [K.MODE_OBSERVE, K.MODE_GATE])
    def test_a_crashed_node_mutes_in_gate_mode_only(
        self, monkeypatch: pytest.MonkeyPatch, mode: str
    ) -> None:
        """FAIL_CLOSED belongs to the gate; OBSERVE only listens and passes the sound."""
        try:
            tone = H.s_Tone(0.2)
            outputs: list[np.ndarray] = []
            for heard in (tone, 0.5 - tone):
                with monkeypatch.context() as patched:
                    node = self.c_CrashedNode(
                        patched, {K.KEY_GATE_MODE: mode, K.KEY_FAIL_POLICY: K.POLICY_CLOSED}
                    )
                    outputs.append(H.s_Run(node, heard))
            out = outputs[0]
            if mode == K.MODE_OBSERVE:
                np.testing.assert_array_equal(out, tone[: out.shape[0]])
                return
            np.testing.assert_array_equal(out, outputs[1])  # whatever the microphone hears
            tail = K.RATE // 100  # 10 ms, in which only the last value from before decays
            assert not np.any(out[tail:])
            assert np.all(np.diff(np.abs(out[:tail])) <= 0.0)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    @pytest.mark.parametrize("policy", [K.POLICY_OPEN, K.POLICY_CLOSED])
    def test_a_crashed_node_shows_its_fault(
        self, monkeypatch: pytest.MonkeyPatch, policy: str
    ) -> None:
        """Telemetry and status say fault and no speech instead of the last good block."""
        try:
            node = self.c_CrashedNode(monkeypatch, {K.KEY_FAIL_POLICY: policy})
            assert H.s_Metric(node, "speech_active") is True
            H.s_Run(node, H.s_Tone(0.2))
            assert H.s_Metric(node, K.TEL_FAULT) is True
            assert H.s_Metric(node, "speech_active") is False
            assert H.s_Metric(node, K.TEL_GAIN) == (1.0 if policy == K.POLICY_OPEN else 0.0)
            assert node.m_get_vad_status().m_vad_fault is True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_CrashedNode(monkeypatch: pytest.MonkeyPatch, params: dict[str, object]) -> Any:
        """A node that heard speech for a second and whose own code fails from now on."""
        try:

            def fail(*_args: object) -> int:
                """Break the block outside the detector."""
                raise RuntimeError("node bug")

            node = H.s_Make(ScriptedVadRunner(H.s_Flat(400, 0.95)), {**BASE, **params})
            H.s_Run(node, H.s_Tone(1.0))
            monkeypatch.setattr(SpeechDecisionEngine, "m_run", fail)
            return node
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

    @pytest.mark.parametrize("broken", ["heuristic", "resampler"])
    def test_a_failing_step_is_a_fault_and_not_silence(
        self, monkeypatch: pytest.MonkeyPatch, broken: str
    ) -> None:
        """Whatever step of the detection breaks, the gate fails open instead of muting."""
        try:

            def fail(*_args: object) -> np.ndarray:
                """Break one step."""
                raise RuntimeError("broken step")

            if broken == "heuristic":
                node = H.s_Make(HeuristicVadRunner(), BASE)
                monkeypatch.setattr(FftEngine, "s_Rfft", staticmethod(fail))
            else:
                node = H.s_Make(ScriptedVadRunner(H.s_Flat(400, 0.02)), BASE)
                monkeypatch.setattr(ResampledHopSource, "m_hops", fail)
            out = H.s_Run(node, H.s_Tone(1.0))
            assert H.s_Metric(node, K.TEL_FAULT) is True
            assert float(np.sqrt(np.mean(out[-K.RATE // 4 :] ** 2))) > 0.15
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("owner", "step"),
        [
            (OnePoleSmoother, "s_Blend"),
            (SpeechGateStateMachine, "m_step"),
            (VadInferenceWorker, "m_drain_hops"),
        ],
    )
    @pytest.mark.parametrize("policy", [K.POLICY_OPEN, K.POLICY_CLOSED])
    def test_a_decision_that_fails_does_not_hold_the_gate(
        self, monkeypatch: pytest.MonkeyPatch, policy: str, owner: type, step: str
    ) -> None:
        """The fail policy takes over with one log line until a step decides again."""
        try:

            def fail(*_args: object) -> float:
                """Break one step between the detector and the gate."""
                try:
                    raise RuntimeError("broken decision")
                except Exception:
                    raise
                finally:
                    pass

            is_opening = policy == K.POLICY_OPEN
            before = 0.02 if is_opening else 0.95  # the gate rests where the policy is not
            runner = ScriptedVadRunner(H.s_Flat(400, before))
            node = H.s_Make(runner, {**BASE, K.KEY_FAIL_POLICY: policy})
            rested = H.s_Run(node, H.s_Tone(1.0))[-K.RATE // 4 :]
            assert (float(np.max(np.abs(rested))) < 1e-3) == is_opening
            DspLog.s_GetEventRing().m_drain(100_000)
            with monkeypatch.context() as patched:
                patched.setattr(owner, step, fail)
                tail = H.s_Run(node, H.s_Tone(1.0))[-K.RATE // 4 :]
            assert (float(np.max(np.abs(tail))) > 0.25) == is_opening
            assert H.s_Metric(node, K.TEL_FAULT) is True
            codes = [event.m_code for event in DspLog.s_GetEventRing().m_drain(100_000)]
            assert codes.count(DspEventCode.NODE_EXCEPTION) == 1
            healed = H.s_Run(node, H.s_Tone(1.0))[-K.RATE // 4 :]
            assert (float(np.max(np.abs(healed))) < 1e-3) == is_opening
            assert H.s_Metric(node, K.TEL_FAULT) is False
        except Exception:
            raise
        finally:
            pass

    def test_unusable_answers_are_a_fault_until_a_usable_one(self) -> None:
        """A detector that keeps answering NaN fails open; it heals without a reset."""
        try:
            runner = ScriptedVadRunner(H.s_Flat(400, 0.02), K.HOP_20MS)
            node = H.s_Make(runner, BASE)
            H.s_Run(node, H.s_Tone(1.0))
            runner.m_speech = H.s_Flat(400, float("nan"))
            out = H.s_Run(node, H.s_Tone(1.0))
            assert H.s_Metric(node, K.TEL_FAULT) is True
            assert float(np.sqrt(np.mean(out[-K.RATE // 4 :] ** 2))) > 0.15
            runner.m_speech = H.s_Flat(400, 0.02)
            out = H.s_Run(node, H.s_Tone(1.0))
            assert H.s_Metric(node, K.TEL_FAULT) is False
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
