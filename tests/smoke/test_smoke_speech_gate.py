"""Smoke: SpeechGateNode (heuristic backend, no model needed) on the real vocal sample."""

import numpy as np
import pytest

from src.dsp_core import VoiceActivityState
from src.dsp_nodes.speech_gate import SpeechGateTelemetryKeys
from tests.smoke.smoke_constants import SmokeConstants
from tests.smoke.smoke_signals import SmokeSignals
from tests.smoke.utils import Smoke_Rms_Db, Smoke_Run_Blocks
from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

pytestmark = pytest.mark.smoke


class TestSmokeSpeechGate:
    """Finite, bounded, passes speech, closes on silence."""

    def test_vocal_passes_and_silence_is_gated(self) -> None:
        """Real vocal audio is audible after the gate; quiet noise after it closes the gate."""
        try:
            cls = M13PlanLoader.s_Require(K.MODULE_NODES, "SpeechGateNode")
            node = cls(sample_rate=SmokeConstants.RATE)
            assert node.m_apply_parameter_batch({K.KEY_BACKEND: K.BACKEND_HEURISTIC}).m_is_ok()
            clip = SmokeSignals.s_Vocal()
            out = Smoke_Run_Blocks(node, clip)
            assert np.isfinite(out).all() and float(np.max(np.abs(out))) <= 1.0 + 1e-6
            assert float(np.sqrt(np.mean(out**2))) > 0.001
            generator = np.random.default_rng(SmokeConstants.NOISE_SEED)
            amplitude = 10.0 ** (SmokeConstants.SPEECH_GATE_NOISE_DBFS / 20.0)
            noise = (generator.standard_normal(SmokeConstants.RATE) * amplitude).astype(np.float32)
            quiet = Smoke_Run_Blocks(node, noise)
            tail = int(0.8 * SmokeConstants.RATE)  # lookahead + hangover + release of the clip
            drop_db = Smoke_Rms_Db(noise[tail:]) - Smoke_Rms_Db(quiet[tail:])
            assert drop_db >= SmokeConstants.SPEECH_GATE_MIN_DROP_DB, drop_db
            state = H.s_Metric(node, SpeechGateTelemetryKeys.VAD_STATE)
            assert state == VoiceActivityState.SILENT.value
            assert not H.s_Metric(node, SpeechGateTelemetryKeys.SPEECH_ACTIVE)
        except Exception:
            raise
        finally:
            pass
