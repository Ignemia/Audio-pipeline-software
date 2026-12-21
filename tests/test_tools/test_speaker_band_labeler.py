"""SpeakerBandLabeler: bands cover a speaker's formants (FP1-T-11)."""

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants
from tests.support.formant_training_fixtures import FormantTrainingFixtures
from tools.vad_training.speaker_band_labeler import SpeakerBandLabeler


class TestSpeakerBandLabeler:
    """One speaker's clips become five bands inside the network's limits."""

    def __m_clips(self, scale: float) -> list[tuple[np.ndarray, np.ndarray]]:
        """Return a few labelled vowels of one voice."""
        try:
            clips = []
            for first, second in ((350.0, 2000.0), (600.0, 1400.0), (450.0, 1700.0)):
                upper = (2600.0 * scale, 3500.0 * scale, 4500.0 * scale)
                formants = (first * scale, second * scale, *upper)
                audio = FormantTrainingFixtures.s_Vowel(formants, 120.0 * scale, 0.8)
                clips.append((audio, np.ones(audio.shape[0] // 320, dtype=bool)))
            return clips
        except Exception:
            raise
        finally:
            pass

    def test_bands_cover_the_speaker(self) -> None:
        """The bands contain the spoken formants, and a higher voice gives higher bands."""
        try:
            labeler = SpeakerBandLabeler()
            low = labeler.m_label(labeler.m_tracks(self.__m_clips(1.0))).m_get_data()
            high = labeler.m_label(labeler.m_tracks(self.__m_clips(1.2))).m_get_data()
            assert low is not None and high is not None
            spoken = (
                (350.0, 600.0), (1400.0, 2000.0), (2600.0, 2600.0),
                (3500.0, 3500.0), (4500.0, 4500.0),
            )
            for formant, (bottom, top) in enumerate(spoken):
                assert low[formant, 0] <= bottom + 40.0, formant
                assert low[formant, 0] + low[formant, 1] >= top - 40.0, formant
                assert high[formant, 0] > low[formant, 0], formant
                base_low, base_high = FormantVadConstants.BASE_LIMITS_HZ[formant]
                assert base_low <= low[formant, 0] <= base_high
        except Exception:
            raise
        finally:
            pass

    def test_too_little_speech_is_an_error_and_targets_invert_bands(self) -> None:
        """No tracks give an error; target values map back to the same band."""
        try:
            assert SpeakerBandLabeler().m_label([]).m_is_err()
            bands = np.array(
                [[300.0, 300.0], [1200.0, 800.0], [2400.0, 700.0], [3400.0, 600.0], [4300.0, 700.0]]
            )
            targets = SpeakerBandLabeler.s_ToTargets(bands)
            assert np.all(np.abs(targets) <= 1.0)
            for formant in range(FormantVadConstants.FORMANT_COUNT):
                low, high = FormantVadConstants.BASE_LIMITS_HZ[formant]
                base = low * (high / low) ** ((targets[2 * formant] + 1.0) / 2.0)
                assert np.isclose(base, bands[formant, 0])
        except Exception:
            raise
        finally:
            pass
