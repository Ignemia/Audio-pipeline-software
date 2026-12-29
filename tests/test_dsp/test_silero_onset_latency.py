"""T-LAT-1: measured Silero onset latency must fit the <= 250 ms product budget (Q4)."""

import numpy as np

from src.dsp_math import StreamingResampler
from tests.support import SampleAudio
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K
from tests.support.vad_runner_fixtures import VadRunnerFixtures as F


class TestSileroOnsetLatency:
    """Informative distribution check; hard-fails only above the product ceiling."""

    def test_onset_detection_delay_fits_the_latency_budget(self) -> None:
        """Time from the end of the last quiet 10 ms frame (noise floor + 6 dB) to P >= 0.5."""
        try:
            runner = F.s_Make(K.BACKEND_SILERO)
            rs = StreamingResampler()
            assert rs.m_configure(48000, K.MODEL_RATE).m_is_ok()
            sig = rs.m_process(SampleAudio.s_Seconds(12.0))
            probs = F.s_Probabilities(runner, sig)
            hop_ms = 1000.0 * K.HOP_SILERO / K.MODEL_RATE
            above = probs >= K.DEFAULT_ON
            onsets = np.flatnonzero(above[1:] & ~above[:-1]) + 1
            frame = K.MODEL_RATE // 100
            n_frames = sig.shape[0] // frame
            rms = np.sqrt(np.mean(sig[: n_frames * frame].reshape(n_frames, frame) ** 2, axis=1))
            rms_db = 20.0 * np.log10(np.maximum(rms, 1e-9))
            quiet_db = float(np.percentile(rms_db, 20)) + 6.0
            win_frames = 50
            delays = []
            for k in onsets:
                end = ((k + 1) * K.HOP_SILERO) // frame
                lo = max(0, end - win_frames)
                quiet = np.flatnonzero(rms_db[lo:end] < quiet_db)
                # No quiet frame in the window: detected later than the window is long.
                late = win_frames * 10.0
                delays.append((end - (lo + quiet[-1] + 1)) * 10.0 if quiet.size else late)
            assert len(delays) >= 8, "the committed recording holds more speech onsets"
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
