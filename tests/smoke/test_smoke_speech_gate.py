"""Smoke: SpeechGateNode (heuristic backend, no model needed) on the real vocal sample."""

import numpy as np
import pytest

from tests.smoke.smoke_constants import SmokeConstants
from tests.smoke.smoke_signals import SmokeSignals
from tests.smoke.utils import Smoke_Run_Blocks
from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

pytestmark = pytest.mark.smoke


class TestSmokeSpeechGate:
    """Finite, bounded, passes speech, closes on silence."""

    def test_vocal_passes_and_silence_is_gated(self) -> None:
        """Real vocal audio is finite and audible after the gate; digital silence stays silent."""
        try:
            cls = M13PlanLoader.s_Require(K.MODULE_NODES, "SpeechGateNode")
            node = cls(sample_rate=SmokeConstants.RATE)
            assert node.m_apply_parameter_batch({K.KEY_BACKEND: K.BACKEND_HEURISTIC}).m_is_ok()
            clip = SmokeSignals.s_Vocal()
            out = Smoke_Run_Blocks(node, clip)
            assert np.isfinite(out).all() and float(np.max(np.abs(out))) <= 1.0 + 1e-6
            assert float(np.sqrt(np.mean(out**2))) > 0.001
            quiet = Smoke_Run_Blocks(node, np.zeros(SmokeConstants.RATE, dtype=np.float32))
            tail = int(0.8 * SmokeConstants.RATE)  # lookahead + hangover + release of the clip
            assert float(np.max(np.abs(quiet[tail:]))) < 1e-3
        except Exception:
            raise
        finally:
            pass
