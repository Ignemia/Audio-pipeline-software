"""What the speech gate puts out when its own code fails on a block."""

from typing import Any

import numpy as np
import pytest

from src.dsp_core import DspBaseConstants, VoiceActivityEvent, VoiceActivityReason
from src.dsp_nodes.speech_gate import SpeechDecisionEngine, SpeechGateNode
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as Harness
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as Names

BASE: dict[str, object] = {
    Names.KEY_PRESET: Names.PRESET_CUSTOM,
    Names.KEY_ONSET: 0.0,
    Names.KEY_HANGOVER: 0.0,
    Names.KEY_MIN_HOLD: 0.0,
    Names.KEY_SMOOTH: 0.0,
    Names.KEY_LOOKAHEAD: 40,
}
WARM_UP = 100 * Names.BLOCK
LARGEST_OFFERED = DspBaseConstants.MAX_BLOCK_SAMPLES
ABOVE_SCRATCH = 2 * LARGEST_OFFERED


@pytest.mark.expects_node_faults
class TestSpeechGateCrashFallback:
    """The gate has been open on speech for a second when every further block fails."""

    @staticmethod
    def c_Sound() -> np.ndarray:
        """Noise, so that every sample shows its own place in time."""
        try:
            noise = np.random.default_rng(5).normal(0.0, 0.1, 2 * WARM_UP)
            return np.asarray(noise, np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Crashed(monkeypatch: pytest.MonkeyPatch, policy: str, sound: np.ndarray) -> Any:
        """A node with the key held down after the first half of the sound; it fails from now on."""
        try:

            def fail(*_args: object) -> np.ndarray:
                """The bug in the node."""
                raise RuntimeError("node bug")

            runner = ScriptedVadRunner(Harness.s_Flat(400, 0.95), Names.HOP_20MS)
            node = Harness.s_Make(runner, {**BASE, Names.KEY_FAIL_POLICY: policy})
            Harness.s_Run(node, sound[:WARM_UP])
            events: list[VoiceActivityEvent] = []
            node.m_consume_vad_events(events, 64)
            assert events[-1].m_active
            monkeypatch.setattr(SpeechGateNode, "m_process_core", fail)
            return node
        except Exception:
            raise
        finally:
            pass

    def test_fail_open_keeps_the_sound_and_its_delay(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """No sample is lost, repeated or moved: other nodes and the monitor stay in step."""
        try:
            sound = self.c_Sound()
            node = self.c_Crashed(monkeypatch, Names.POLICY_OPEN, sound)
            delay = node.m_get_latency_samples()
            assert delay > Names.BLOCK
            out = Harness.s_Run(node, sound[WARM_UP:])
            np.testing.assert_array_equal(out, sound[WARM_UP - delay : -delay])
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("failures", [1, 10_000])
    @pytest.mark.parametrize("block", [Names.BLOCK, 1024, 4096])
    def test_a_crash_late_in_a_block_moves_no_sound(
        self, monkeypatch: pytest.MonkeyPatch, block: int, failures: int
    ) -> None:
        """The block is in the delay already when the detector fails; it is not stored again."""
        try:
            sound = self.c_Sound()
            runner = ScriptedVadRunner(Harness.s_Flat(400, 0.95), Names.HOP_20MS)
            node = Harness.s_Make(runner, {**BASE, Names.KEY_FAIL_POLICY: Names.POLICY_OPEN})
            Harness.s_Run(node, sound[:WARM_UP])
            detect = SpeechDecisionEngine.m_run
            calls = [0]

            def fail(engine: SpeechDecisionEngine, audio: np.ndarray, count: int) -> object:
                """Fail for the given number of blocks, then work again."""
                calls[0] += 1
                if calls[0] <= failures:
                    raise RuntimeError("node bug")
                return detect(engine, audio, count)

            monkeypatch.setattr(SpeechDecisionEngine, "m_run", fail)
            out = Harness.s_Run(node, sound[WARM_UP:], block)
            assert calls[0] > 1
            start = WARM_UP - node.m_get_latency_samples()
            np.testing.assert_array_equal(out, sound[start : start + out.size])
        except Exception:
            raise
        finally:
            pass

    def test_fail_closed_is_silent_from_the_first_block(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Nothing of the sound that still waits in the delay gets out either."""
        try:
            sound = self.c_Sound()
            node = self.c_Crashed(monkeypatch, Names.POLICY_CLOSED, sound)
            out = Harness.s_Run(node, sound[WARM_UP:])
            assert out.size and not np.any(out)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", [LARGEST_OFFERED, ABOVE_SCRATCH])
    def test_fail_closed_is_silent_for_a_large_block(
        self, monkeypatch: pytest.MonkeyPatch, block: int
    ) -> None:
        """No block size lets the microphone through a gate that must fail closed."""
        try:
            sound = self.c_Sound()
            node = self.c_Crashed(monkeypatch, Names.POLICY_CLOSED, sound)
            for _ in range(2):
                out = node.m_process(np.resize(sound, block))
                assert out.size == block and not np.any(out)
        except Exception:
            raise
        finally:
            pass

    def test_fail_open_delays_the_largest_offered_block(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Every block size of the Settings page keeps the delay."""
        try:
            sound = self.c_Sound()
            node = self.c_Crashed(monkeypatch, Names.POLICY_OPEN, sound)
            delay = node.m_get_latency_samples()
            out = Harness.s_Run(node, sound[WARM_UP:], LARGEST_OFFERED)
            start = WARM_UP - delay
            np.testing.assert_array_equal(out, sound[start : start + out.size])
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("policy", [Names.POLICY_OPEN, Names.POLICY_CLOSED])
    def test_the_held_key_is_let_go_once(
        self, monkeypatch: pytest.MonkeyPatch, policy: str
    ) -> None:
        """Push-to-talk must not stay pressed in the game; the reason given is the fault."""
        try:
            sound = self.c_Sound()
            node = self.c_Crashed(monkeypatch, policy, sound)
            Harness.s_Run(node, sound[WARM_UP:])
            events: list[VoiceActivityEvent] = []
            node.m_consume_vad_events(events, 64)
            seen = [(event.m_active, event.m_reason) for event in events]
            assert seen == [(False, VoiceActivityReason.FAULT)]
        except Exception:
            raise
        finally:
            pass

    def test_a_block_above_the_prepared_size_passes(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """FAIL_OPEN has no room to delay such a block: it goes through as it came."""
        try:
            sound = self.c_Sound()
            node = self.c_Crashed(monkeypatch, Names.POLICY_OPEN, sound)
            block = sound[:ABOVE_SCRATCH]
            np.testing.assert_array_equal(node.m_process(block.copy()), block)
        except Exception:
            raise
        finally:
            pass
