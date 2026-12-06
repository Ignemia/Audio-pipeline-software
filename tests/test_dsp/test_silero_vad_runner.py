"""SileroVadRunner against the real pinned model (skipped when model or onnxruntime is absent)."""

import numpy as np

from src.dsp_math import StreamingResampler
from tests.support import SampleAudio
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K
from tests.support.vad_runner_fixtures import VadRunnerFixtures as F


class TestSileroVadRunner:
    """Behavioural checks mirroring silero_vad/utils_vad.py OnnxWrapper."""

    def test_speech_fixture_high_and_click_fixture_low(self) -> None:
        """Real vocal sample peaks > 0.5; 12 ms clicks stay < 0.2 on average."""
        try:
            runner = F.s_Make(K.BACKEND_SILERO)
            assert runner.m_get_hop_samples() == K.HOP_SILERO
            rs = StreamingResampler()
            assert rs.m_configure(48000, K.MODEL_RATE).m_is_ok()
            speech16 = rs.m_process(SampleAudio.s_Seconds(5.0))
            probs = F.s_Probabilities(runner, speech16)
            assert float(np.percentile(probs, 95)) > 0.5
            runner.m_reset()
            clicks = F.s_Probabilities(runner, F.s_NoiseAndClicks(3.0))
            assert float(np.mean(clicks[5:])) < 0.2
        except Exception:
            raise
        finally:
            pass

    def test_reset_restores_state_and_context(self) -> None:
        """Two runs separated by m_reset are bit-identical (state[2,1,128] and 64-sample."""
        try:
            runner = F.s_Make(K.BACKEND_SILERO)
            sig = F.s_Speechlike(2.0)
            a = F.s_Probabilities(runner, sig)
            runner.m_reset()
            b = F.s_Probabilities(runner, sig)
            np.testing.assert_array_equal(a, b)
        except Exception:
            raise
        finally:
            pass

    def test_state_carries_across_hops(self) -> None:
        """Without reset the second pass over the same signal differs (LSTM state is stateful)."""
        try:
            runner = F.s_Make(K.BACKEND_SILERO)
            sig = F.s_Speechlike(1.0)
            a = F.s_Probabilities(runner, sig)
            b = F.s_Probabilities(runner, sig)
            assert not np.array_equal(a, b)
        except Exception:
            raise
        finally:
            pass
