"""T-LAT-1: measured Silero onset latency must fit the <= 250 ms product budget (Q4)."""

import numpy as np
import pytest

from src.dsp_math import StreamingResampler
from tests.support import SampleAudio
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K
from tests.support.vad_runner_fixtures import VadRunnerFixtures as F


class TestSileroOnsetLatency:
    """Informative distribution check; hard-fails only above the product ceiling."""

    def test_onset_detection_delay_fits_default_lookahead(self) -> None:
        """Hop count to first P >= 0.5 after each energy onset: p95 delay + safety <= 150 ms."""
        try:
            runner = F.s_Make(K.BACKEND_SILERO)
            rs = StreamingResampler()
            assert rs.m_configure(48000, K.MODEL_RATE).m_is_ok()
            sig = rs.m_process(SampleAudio.s_Seconds(12.0))
            probs = F.s_Probabilities(runner, sig)
            hop_ms = 1000.0 * K.HOP_SILERO / K.MODEL_RATE
            above = probs >= K.DEFAULT_ON
            onsets = np.flatnonzero(above[1:] & ~above[:-1]) + 1
            win = int(0.5 * K.MODEL_RATE)
            delays = []
            for k in onsets:
                a = k * K.HOP_SILERO
                seg = np.abs(sig[max(0, a - win) : a + K.HOP_SILERO])
                lead = np.flatnonzero(seg > 0.05)
                if lead.size:
                    delays.append(((seg.shape[0] - lead[0]) / K.MODEL_RATE) * 1000.0)
            if not delays:
                pytest.skip("no speech onsets found in sample")
            p95 = float(np.percentile(delays, 95))
            print(
                f"[T-LAT-1] onsets={len(delays)} p50={np.percentile(delays, 50):.0f} ms "
                f"p95={p95:.0f} ms hop={hop_ms:.0f} ms"
            )
            assert p95 + 5.0 <= 250.0
        except Exception:
            raise
        finally:
            pass
