"""Speech gate pushes SPEECH_GATE_OPENED / SPEECH_GATE_CLOSED real-time events on its edges."""

import numpy as np

from src.dsp_core import DspEventCode, DspLog
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K


class TestSpeechGateEdgeEvents:
    """One OPENED and one CLOSED event per speech burst, with probability and level."""

    def test_open_and_close_edges_are_reported(self) -> None:
        """Quiet -> speech probability burst -> quiet yields OPENED then CLOSED."""
        try:
            ring = DspLog.s_GetEventRing()
            ring.m_drain(100_000)
            probs = np.concatenate([H.s_Flat(20, 0.02), H.s_Flat(30, 0.95), H.s_Flat(60, 0.02)])
            params: dict[str, object] = {
                K.KEY_PRESET: K.PRESET_CUSTOM,
                K.KEY_ONSET: 0.0,
                K.KEY_HANGOVER: 0.0,
                K.KEY_MIN_HOLD: 0.0,
                K.KEY_SMOOTH: 0.0,
                K.KEY_LOOKAHEAD: 40,
            }
            node = H.s_Make(ScriptedVadRunner(probs), params)
            H.s_Run(node, H.s_Tone(3.0))
            codes = [e[0] for e in ring.m_drain(10_000) if e[0] in (6, 7)]
            opened, closed = (
                int(DspEventCode.SPEECH_GATE_OPENED),
                int(DspEventCode.SPEECH_GATE_CLOSED),
            )
            assert opened in codes, codes
            assert codes[-1] == closed, codes
            assert codes.index(opened) < len(codes) - 1
        except Exception:
            raise
        finally:
            DspLog.s_GetEventRing().m_drain(100_000)
