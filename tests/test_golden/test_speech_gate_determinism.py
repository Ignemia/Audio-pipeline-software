"""Bit-exact determinism of SYNCHRONOUS speech_gate renders (golden vectors recorded at."""

import numpy as np

from tests.golden import GoldenSignalFactory
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K


class TestSpeechGateDeterminism:
    """Two fresh nodes produce identical output for identical input (no threads, no global."""

    def test_scripted_and_heuristic_renders_repeat_bit_exact(self) -> None:
        """Scripted and heuristic backends are reproducible; prerequisite for golden vectors."""
        try:
            sig = GoldenSignalFactory.s_VocalLike(K.RATE)
            probs = np.tile(np.array([0.1, 0.9, 0.9, 0.1], dtype=np.float32), 200)
            outs = [H.s_Run(H.s_Make(ScriptedVadRunner(probs, K.HOP_20MS)), sig) for _ in range(2)]
            np.testing.assert_array_equal(outs[0], outs[1])
            heur = [
                H.s_Run(
                    H.s_Make(
                        ScriptedVadRunner(probs, K.HOP_20MS), {K.KEY_BACKEND: K.BACKEND_HEURISTIC}
                    ),
                    sig,
                )
                for _ in range(2)
            ]
            np.testing.assert_array_equal(heur[0], heur[1])
        except Exception:
            raise
        finally:
            pass
