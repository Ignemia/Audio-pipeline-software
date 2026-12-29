"""Speech gate hook state: bypass releases a held PTT key and the status dict is complete."""

from typing import Any

import numpy as np
import pytest

from src.dsp_core import VoiceActivityEvent, VoiceActivityReason, VoiceActivityState
from src.dsp_nodes.speech_gate.gate_output_stage import GateOutputStage
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K


class TestSpeechGateHookState:
    """T-13003-05 (node leg): disable emits active:false; status reports model and fault flags."""

    @staticmethod
    def c_SpeechRunner() -> ScriptedVadRunner:
        """Script ten silent hops, then sustained speech."""
        try:
            return ScriptedVadRunner(np.concatenate([H.s_Flat(10, 0.02), H.s_Flat(200, 0.95)]))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_SpeakingNode(runner: ScriptedVadRunner | None = None) -> Any:
        """Build a node whose scripted VAD reports sustained speech, and run it past the onset."""
        try:
            params: dict[str, object] = {
                K.KEY_PRESET: K.PRESET_CUSTOM,
                K.KEY_ONSET: 0.0,
                K.KEY_HANGOVER: 0.0,
                K.KEY_MIN_HOLD: 0.0,
                K.KEY_SMOOTH: 0.0,
                K.KEY_LOOKAHEAD: 40,
            }
            node = H.s_Make(runner or TestSpeechGateHookState.c_SpeechRunner(), params)
            H.s_Run(node, H.s_Tone(1.0))
            return node
        except Exception:
            raise
        finally:
            pass

    def test_disabling_the_node_publishes_inactive(self) -> None:
        """A bypassed node can never leave an external PTT key pressed."""
        try:
            node = self.c_SpeakingNode()
            assert node.m_get_vad_snapshot().m_active is True
            node.m_set_enabled(False)
            node.m_process(H.s_Tone(0.01)[:128])
            pending: list[VoiceActivityEvent] = []
            node.m_consume_vad_events(pending, 64)
            assert pending[-1].m_active is False
            assert pending[-1].m_reason.value == "bypass"
            for event in (pending[-1], node.m_get_vad_snapshot()):  # KD-052
                assert event.m_state == VoiceActivityState.SILENT
                assert event.m_probability == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_re_enabling_in_silence_does_not_press_again(self) -> None:
        """KD-025: the decision from before a bypass is forgotten, so silence stays released."""
        try:
            runner = self.c_SpeechRunner()
            node = self.c_SpeakingNode(runner)
            node.m_set_enabled(False)
            H.s_Run(node, H.s_Tone(0.2))
            runner.m_speech = H.s_Flat(runner.m_index + 1, 0.02)
            events: list[VoiceActivityEvent] = []
            node.m_consume_vad_events(events, 64)
            node.m_set_enabled(True)
            H.s_Run(node, np.zeros(K.RATE, dtype=np.float32))
            events.clear()
            node.m_consume_vad_events(events, 64)
            assert [e for e in events if e.m_active] == []
            assert node.m_get_vad_snapshot().m_active is False
        except Exception:
            raise
        finally:
            pass

    def test_speech_after_a_bypass_presses_again(self) -> None:
        """Forgetting the old decision does not stop new speech from being detected."""
        try:
            node = self.c_SpeakingNode()
            node.m_set_enabled(False)
            H.s_Run(node, H.s_Tone(0.2))
            node.m_set_enabled(True)
            H.s_Run(node, H.s_Tone(0.5))
            assert node.m_get_vad_snapshot().m_active is True
        except Exception:
            raise
        finally:
            pass

    def test_status_has_documented_keys(self) -> None:
        """m_get_vad_status carries node, state, backend, model and fault flags."""
        try:
            node = self.c_SpeakingNode()
            status = node.m_get_vad_status().m_to_dict()
            for key in (
                "node_id",
                "active",
                "probability",
                "state",
                "backend",
                "model_loaded",
                "vad_fault",
            ):
                assert key in status
            assert status["vad_fault"] is False
        except Exception:
            raise
        finally:
            pass

    def test_status_does_not_wait_for_the_first_block(self) -> None:
        """A loaded or missing model is reported while the engine is stopped or bypassed."""
        try:
            runner = self.c_SpeechRunner()
            node = H.s_Make(runner, {})
            assert node.m_get_vad_status().m_model_loaded is True
            assert node.m_get_vad_status().m_vad_fault is False
            runner.m_ready = False
            assert node.m_get_vad_status().m_model_loaded is False
            assert node.m_get_vad_status().m_vad_fault is True
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("leave", ["bypass", "unwire"])
    @pytest.mark.parametrize("before", [0.02, 0.95])
    def test_returning_gate_is_closed_and_replays_nothing(self, leave: str, before: float) -> None:
        """KD-036: after a bypass or a rewire, noise stays out and old sound is gone."""
        try:
            noise = H.s_Tone(0.5)
            for back in (noise, np.zeros_like(noise)):
                script = np.concatenate([H.s_Flat(10, 0.02), H.s_Flat(400, before)])
                runner = ScriptedVadRunner(script)
                node = H.s_Make(runner, {})
                H.s_Run(node, noise)
                if leave == "bypass":
                    node.m_set_enabled(False)
                    H.s_Run(node, noise)
                    node.m_set_enabled(True)
                else:
                    node.m_release_vad(VoiceActivityReason.BYPASS)
                runner.m_speech = H.s_Flat(1000, 0.02)
                out = H.s_Run(node, back)
                fade = K.RATE * 20 // 1000 if leave == "bypass" else 0  # KD-023: 20 ms blend
                assert float(np.max(np.abs(out[fade:]))) < K.CLOSED_PEAK
        except Exception:
            raise
        finally:
            pass

    def test_a_gate_that_could_not_be_emptied_says_so_and_releases_the_key(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """ARCH-R4-03: old sound that stays is reported, and the key never stays pressed."""
        try:
            unwired, resumed = self.c_SpeakingNode(), self.c_SpeakingNode()
            monkeypatch.setattr(GateOutputStage, "m_clear_delay", lambda _stage: False)
            for node in (unwired, resumed):
                assert node.m_get_vad_snapshot().m_active is True
                if node is resumed:
                    assert node.m_prepare_resume() == 0
                else:
                    assert node.m_release_vad(VoiceActivityReason.BYPASS) is False
                assert node.m_get_vad_snapshot().m_active is False
        except Exception:
            raise
        finally:
            pass

    def test_observe_mode_comes_back_transparent(self) -> None:
        """OBSERVE never gates, so the first block after a bypass is the input itself."""
        try:
            node = H.s_Make(self.c_SpeechRunner(), {K.KEY_GATE_MODE: K.MODE_OBSERVE})
            tone = H.s_Tone(0.2)
            H.s_Run(node, tone)
            node.m_set_enabled(False)
            H.s_Run(node, tone)
            node.m_set_enabled(True)
            np.testing.assert_array_equal(H.s_Run(node, tone), tone)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("closed_by", ["bypass", "silence"])
    def test_observe_mode_takes_effect_on_a_closed_gate(self, closed_by: str) -> None:
        """KD-057: the audio is not delayed any more, as the reported latency of 0 says."""
        try:
            script = np.concatenate([H.s_Flat(10, 0.02), H.s_Flat(50, 0.95), H.s_Flat(400, 0.02)])
            node = self.c_SpeakingNode(ScriptedVadRunner(script))
            tone = H.s_Tone(0.5)
            if closed_by == "bypass":
                node.m_set_enabled(False)
            H.s_Run(node, tone)
            assert node.m_set_parameter(K.KEY_GATE_MODE, K.MODE_OBSERVE).m_is_ok()
            node.m_set_enabled(True)
            assert node.m_get_latency_samples() == 0
            H.s_Run(node, tone)
            np.testing.assert_array_equal(H.s_Run(node, tone), tone)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", [128, 4096])
    def test_switching_to_observe_while_speaking_has_no_step(self, block: int) -> None:
        """KD-057: the mode changes at the closed point, and the fade-in is never cut short."""
        try:
            node = self.c_SpeakingNode()
            t = np.arange(int(1.2 * K.RATE)) / K.RATE
            tone = (0.5 * np.sin(2.0 * np.pi * 100.0 * t)).astype(np.float32)
            blocks = [tone[i : i + block] for i in range(0, tone.shape[0] - block + 1, block)]
            before = int(0.3 * K.RATE) // block
            out = [node.m_process(b).copy() for b in blocks[:before]]
            assert node.m_set_parameter(K.KEY_GATE_MODE, K.MODE_OBSERVE).m_is_ok()
            out += [node.m_process(b).copy() for b in blocks[before:]]
            settled = np.concatenate(out)[int(0.1 * K.RATE) :]  # past the start of this tone
            assert float(np.max(np.abs(np.diff(settled)))) < 0.02
            np.testing.assert_array_equal(out[-1], blocks[len(out) - 1])
        except Exception:
            raise
        finally:
            pass

    def test_key_stays_up_while_the_bypassed_gate_fades_out(self) -> None:
        """KD-023: the audio blends for 20 ms after a bypass, but speech does not press again."""
        try:
            node = self.c_SpeakingNode()
            assert node.m_get_vad_snapshot().m_active is True
            spoken: list[VoiceActivityEvent] = []
            node.m_consume_vad_events(spoken, 64)
            assert spoken and spoken[-1].m_active is True
            node.m_set_enabled(False)
            for _ in range(8):
                node.m_process(H.s_Tone(0.01)[:128])
            events: list[VoiceActivityEvent] = []
            node.m_consume_vad_events(events, 64)
            assert events and not any(e.m_active for e in events)
            snapshot = node.m_get_vad_snapshot()
            assert snapshot.m_active is False and snapshot.m_state == VoiceActivityState.SILENT
        except Exception:
            raise
        finally:
            pass
