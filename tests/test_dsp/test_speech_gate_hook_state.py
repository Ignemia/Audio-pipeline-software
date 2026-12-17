"""Speech gate hook state: bypass releases a held PTT key and the status dict is complete."""

from typing import Any

import numpy as np

from src.dsp_core import VoiceActivityEvent
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K


class TestSpeechGateHookState:
    """T-13003-05 (node leg): disable emits active:false; status reports model and fault flags."""

    @staticmethod
    def c_SpeakingNode() -> Any:
        """Build a node whose scripted VAD reports sustained speech, and run it past the onset."""
        try:
            probs = np.concatenate([H.s_Flat(10, 0.02), H.s_Flat(200, 0.95)])
            params: dict[str, object] = {
                K.KEY_PRESET: K.PRESET_CUSTOM,
                K.KEY_ONSET: 0.0,
                K.KEY_HANGOVER: 0.0,
                K.KEY_MIN_HOLD: 0.0,
                K.KEY_SMOOTH: 0.0,
                K.KEY_LOOKAHEAD: 40,
            }
            node = H.s_Make(ScriptedVadRunner(probs), params)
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
        except Exception:
            raise
        finally:
            pass

    def test_status_has_documented_keys(self) -> None:
        """m_get_vad_status carries node, state, backend, model and fault flags."""
        try:
            node = self.c_SpeakingNode()
            status = node.m_get_vad_status()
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
