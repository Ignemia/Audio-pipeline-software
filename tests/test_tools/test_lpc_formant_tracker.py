"""LpcFormantTracker on synthetic vowels with known formants (FP1-T-10)."""

import numpy as np

from tests.support.formant_training_fixtures import FormantTrainingFixtures
from tools.vad_training.lpc_formant_tracker import LpcFormantTracker


class TestLpcFormantTracker:
    """Formants are found within 10 % at several pitches."""

    def test_finds_known_formants(self) -> None:
        """Three vowels, three pitches: the median estimate is close to the truth."""
        try:
            tracker = LpcFormantTracker()
            vowels = ((700.0, 1200.0, 2600.0), (300.0, 2200.0, 2900.0), (450.0, 900.0, 2400.0))
            for formants in vowels:
                for pitch in (100.0, 160.0, 220.0):
                    audio = FormantTrainingFixtures.s_Vowel(formants, pitch, 0.6)
                    track = tracker.m_track(audio)[5:]
                    median = np.nanmedian(track, axis=0)
                    assert np.allclose(median, formants, rtol=0.10), (formants, pitch, median)
        except Exception:
            raise
        finally:
            pass

    def test_silence_has_no_formants(self) -> None:
        """Digital silence gives NaN, not numbers."""
        try:
            track = LpcFormantTracker().m_track(np.zeros(3200, dtype=np.float32))
            assert track.shape == (10, 3) and np.isnan(track).all()
        except Exception:
            raise
        finally:
            pass
