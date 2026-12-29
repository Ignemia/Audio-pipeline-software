"""When the push-to-talk key is let go: after speech, and when the detector hangs."""

from typing import Any

import numpy as np
import pytest

from src.dsp_core import VoiceActivityEvent, VoiceActivityReason
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness
from tests.support.speech_gate_test_constants import SpeechGateTestConstants

LOOKAHEAD_MS = 100
RELEASE_MS = 60.0
HOLD_SAMPLES = round((LOOKAHEAD_MS + RELEASE_MS) * SpeechGateTestConstants.RATE / 1000)
BASE: dict[str, object] = {
    SpeechGateTestConstants.KEY_PRESET: SpeechGateTestConstants.PRESET_CUSTOM,
    SpeechGateTestConstants.KEY_ONSET: 0.0,
    SpeechGateTestConstants.KEY_HANGOVER: 0.0,
    SpeechGateTestConstants.KEY_MIN_HOLD: 0.0,
    SpeechGateTestConstants.KEY_SMOOTH: 0.0,
    SpeechGateTestConstants.KEY_LOOKAHEAD: LOOKAHEAD_MS,
    SpeechGateTestConstants.KEY_RELEASE: RELEASE_MS,
}
SPEECH, PAUSE = 0.95, 0.02


class TestSpeechGateKeyRelease:
    """A scripted detector; the events are consumed after each block, as the broadcaster does."""

    WARMED_HOPS: int = 40

    @staticmethod
    def c_Play(
        node: Any, sound: np.ndarray
    ) -> tuple[list[tuple[int, VoiceActivityEvent]], list[bool], np.ndarray]:
        """Return the events with the block they came after, the decision per block, the sound."""
        try:
            events: list[tuple[int, VoiceActivityEvent]] = []
            decisions: list[bool] = []
            out = np.zeros_like(sound)
            for start in range(
                0, sound.shape[0] - SpeechGateTestConstants.BLOCK + 1, SpeechGateTestConstants.BLOCK
            ):
                part = slice(start, start + SpeechGateTestConstants.BLOCK)
                out[part] = node.m_process(sound[part].copy())
                found: list[VoiceActivityEvent] = []
                node.m_consume_vad_events(found, 10)
                events.extend((len(decisions), event) for event in found)
                decisions.append(
                    bool(SpeechGateHarness.s_Metric(node, SpeechGateTestConstants.TEL_ACTIVE))
                )
            return events, decisions, out
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Script(*parts: tuple[int, float]) -> ScriptedVadRunner:
        """Return a detector that reports each probability for this number of 20 ms hops."""
        try:
            return ScriptedVadRunner(
                np.concatenate([SpeechGateHarness.s_Flat(*part) for part in parts])
            )
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("is_aligned", [True, False])
    def test_the_key_is_held_until_the_end_of_the_sentence_is_out(self, is_aligned: bool) -> None:
        """It is let go lookahead + release after the decision; without the setting at once."""
        try:
            runner = self.c_Script((self.WARMED_HOPS, SPEECH), (60, PAUSE))
            node = SpeechGateHarness.s_Make(
                runner, {**BASE, SpeechGateTestConstants.KEY_PTT_ALIGN: is_aligned}
            )
            events, decisions, out = self.c_Play(node, SpeechGateHarness.s_Tone(2.0))
            assert [event.m_active for _, event in events] == [True, False]
            (pressed, _), (released, event) = events
            assert event.m_reason == VoiceActivityReason.DECISION
            decided = decisions.index(False, pressed)
            if is_aligned:
                held = (released - decided + 1) * SpeechGateTestConstants.BLOCK
                assert HOLD_SAMPLES <= held < HOLD_SAMPLES + SpeechGateTestConstants.BLOCK
                assert (
                    np.max(np.abs(out[(released + 1) * SpeechGateTestConstants.BLOCK :]))
                    < SpeechGateTestConstants.CLOSED_PEAK
                )
            else:
                assert released == decided
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("is_aligned", [True, False])
    def test_a_short_breath_does_not_let_the_key_go(self, is_aligned: bool) -> None:
        """Speech goes on within the hold: no release. Without the setting each breath is one."""
        try:
            breath, words = (5, PAUSE), (10, SPEECH)  # two breaths are longer than the hold
            runner = self.c_Script((self.WARMED_HOPS, SPEECH), breath, words, breath, (60, SPEECH))
            node = SpeechGateHarness.s_Make(
                runner, {**BASE, SpeechGateTestConstants.KEY_PTT_ALIGN: is_aligned}
            )
            events, decisions, _ = self.c_Play(node, SpeechGateHarness.s_Tone(2.0))
            assert False in decisions[events[0][0] :], "the detector heard the breath"
            wanted = [True] if is_aligned else [True, False, True, False, True]
            assert [event.m_active for _, event in events] == wanted
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "policy", [SpeechGateTestConstants.POLICY_OPEN, SpeechGateTestConstants.POLICY_CLOSED]
    )
    @pytest.mark.parametrize("heard", [SPEECH, PAUSE])
    def test_a_detector_that_hangs_is_a_fault(
        self, monkeypatch: pytest.MonkeyPatch, policy: str, heard: float
    ) -> None:
        """No answer for longer than the stall time: the policy decides, and the key goes up."""
        try:
            node = SpeechGateHarness.s_Make(
                self.c_Script((400, heard)),
                {**BASE, SpeechGateTestConstants.KEY_FAIL_POLICY: policy},
            )
            before, _, _ = self.c_Play(node, SpeechGateHarness.s_Tone(1.0))
            assert [event.m_active for _, event in before] == [True] * (heard == SPEECH)
            SpeechGateHarness.s_UseWorkerWithoutThread(monkeypatch, node)
            stall = round(SpeechGateConstants.STALL_MS * SpeechGateTestConstants.RATE / 1000)
            waiting = SpeechGateHarness.s_Tone(1.0)[
                : stall // SpeechGateTestConstants.BLOCK * SpeechGateTestConstants.BLOCK
            ]
            assert self.c_Play(node, waiting)[0] == []
            assert not SpeechGateHarness.s_Metric(node, SpeechGateTestConstants.TEL_FAULT), (
                "a late answer is no fault yet"
            )

            events, _, out = self.c_Play(node, SpeechGateHarness.s_Tone(1.0))
            assert SpeechGateHarness.s_Metric(node, SpeechGateTestConstants.TEL_FAULT)
            released = [(index, one.m_active, one.m_reason) for index, one in events]
            fault = (0, False, VoiceActivityReason.FAULT)
            assert released == ([fault] if heard == SPEECH else [])
            level = float(np.sqrt(np.mean(np.square(out[-SpeechGateTestConstants.RATE // 4 :]))))
            assert level > 0.15 if policy == SpeechGateTestConstants.POLICY_OPEN else level < 1e-3
        except Exception:
            raise
        finally:
            pass
