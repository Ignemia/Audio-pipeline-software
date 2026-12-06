"""Q5: singing is not speaking by default; singingOpensGate is an explicit toggle."""

from typing import Any

import numpy as np

from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

HOPS = 400


class TestSpeechGateSinging:
    """Two-head scripted runner, default off, toggle on, runners without a singing head."""

    @staticmethod
    def c_Node(with_singing_head: bool, toggle: bool) -> Any:
        """Singing-only recording (speech head low, singing head high)."""
        try:
            sing = H.s_Flat(HOPS, 0.95) if with_singing_head else None
            runner = ScriptedVadRunner(H.s_Flat(HOPS, 0.05), K.HOP_20MS, singing=sing)
            params = {
                K.KEY_PRESET: K.PRESET_CUSTOM,
                K.KEY_ONSET: 0.0,
                K.KEY_HANGOVER: 0.0,
                K.KEY_MIN_HOLD: 0.0,
                K.KEY_SMOOTH: 0.0,
                K.KEY_LOOKAHEAD: 40,
                K.KEY_SINGING: toggle,
            }
            return H.s_Make(runner, params)
        except Exception:
            raise
        finally:
            pass

    def test_default_is_off_and_singing_keeps_gate_closed(self) -> None:
        """singingOpensGate defaults False; with it off a singing-only signal stays closed."""
        try:
            default = H.s_Make(ScriptedVadRunner(H.s_Flat(5, 0.5), K.HOP_20MS))
            assert default.m_get_parameter(K.KEY_SINGING).m_get_data() is False
            node = self.c_Node(True, False)
            out = H.s_Run(node, H.s_Tone(2.0))
            assert float(np.max(np.abs(out[-K.RATE :]))) < 1e-3
        except Exception:
            raise
        finally:
            pass

    def test_toggle_on_opens_gate_for_singing(self) -> None:
        """With the toggle on, the singing head opens the gate (p_eff = max(speech, singing))."""
        try:
            node = self.c_Node(True, True)
            out = H.s_Run(node, H.s_Tone(2.0))
            assert float(np.sqrt(np.mean(out[-K.RATE :] ** 2))) > 0.15
        except Exception:
            raise
        finally:
            pass

    def test_runner_without_singing_head_ignores_toggle(self) -> None:
        """Silero-like runners (no head) behave identically with the toggle on or off."""
        try:
            on = H.s_Run(self.c_Node(False, True), H.s_Tone(2.0))
            off = H.s_Run(self.c_Node(False, False), H.s_Tone(2.0))
            np.testing.assert_array_equal(on, off)
            assert float(np.max(np.abs(on[-K.RATE :]))) < 1e-3
        except Exception:
            raise
        finally:
            pass
