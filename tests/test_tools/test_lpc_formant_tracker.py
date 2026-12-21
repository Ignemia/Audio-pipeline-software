"""LpcFormantTracker on synthetic vowels with known formants (FP1-T-10)."""

import numpy as np

from tests.support.formant_training_fixtures import FormantTrainingFixtures
from tools.vad_training.lpc_formant_tracker import LpcFormantTracker


class TestLpcFormantTracker:
    """Formants are found within 10 % at several pitches."""

    def test_finds_known_formants(self) -> None:
        """Five resonances, three pitches: each is found, F4 never stands in for F3."""
        try:
            tracker = LpcFormantTracker()
            vowels = ((700.0, 1200.0, 2600.0), (300.0, 2200.0, 2900.0), (450.0, 900.0, 2400.0))
            for lower in vowels:
                for pitch in (100.0, 160.0, 220.0):
                    high = pitch > 165.0
                    upper = (3900.0, 4900.0) if high else (3400.0, 4400.0)
                    formants = lower + upper
                    audio = FormantTrainingFixtures.s_Vowel(formants, pitch, 0.6)
                    median = np.nanmedian(tracker.m_track(audio, high)[5:], axis=0)
                    assert np.allclose(median, formants, rtol=0.10), (formants, pitch, median)
        except Exception:
            raise
        finally:
            pass

    def test_pitch_is_measured(self) -> None:
        """The median pitch of a vowel is close to its pulse rate; silence has none."""
        try:
            tracker = LpcFormantTracker()
            for pitch in (100.0, 220.0):
                audio = FormantTrainingFixtures.s_Vowel((500.0, 1500.0, 2500.0), pitch, 0.6)
                assert abs(float(np.median(tracker.m_pitch(audio))) - pitch) < 0.05 * pitch
            assert tracker.m_pitch(np.zeros(16000, dtype=np.float32)).shape[0] == 0
        except Exception:
            raise
        finally:
            pass

    def test_silence_has_no_formants(self) -> None:
        """Digital silence gives NaN, not numbers."""
        try:
            track = LpcFormantTracker().m_track(np.zeros(3200, dtype=np.float32))
            assert track.shape == (10, 5) and np.isnan(track).all()
        except Exception:
            raise
        finally:
            pass
