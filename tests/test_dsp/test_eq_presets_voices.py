"""M14 task 14-002: every built-in preset on the recorded voices in tests/samples."""

import numpy as np
import pytest
from scipy.signal import sosfilt

from src.dsp_math import KWeightingLoudnessMeter
from src.dsp_nodes.eq import EqPresetCatalog
from tests.support.eq_probe import EqProbe
from tests.support.sample_audio import SampleAudio
from tests.support.sample_audio_constants import SampleAudioConstants

VOICES = SampleAudioConstants.CLEAN_NAMES + SampleAudioConstants.NOISY_NAMES
CLIP_S = 20.0
QUIETEST_CHANGE_LU = -5.0
LOUDEST_CHANGE_LU = 4.0


class TestEqPresetsOnVoices:
    """No preset breaks the signal or changes the loudness by much."""

    @staticmethod
    def c_LoudnessDb(signal: np.ndarray) -> float:
        """K-weighted (ITU-R BS.1770) mean square of a whole clip, in dB."""
        try:
            sos = KWeightingLoudnessMeter.c_BuildKWeightingSos(SampleAudioConstants.RATE)
            weighted = sosfilt(sos, signal.astype(np.float64))
            return float(10.0 * np.log10(np.mean(weighted**2)))
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("reference", EqPresetCatalog.s_References())
    @pytest.mark.parametrize("name", VOICES)
    def test_output_is_finite_and_about_as_loud(self, name: str, reference: str) -> None:
        """Every sample is a number and the loudness moves between -5 and +4 LU."""
        try:
            voice = SampleAudio.s_Named(name, CLIP_S)
            node = EqProbe.c_Node()
            assert node.m_apply_preset(reference).m_is_ok()
            out = EqProbe.c_Run(node, voice)
            assert np.all(np.isfinite(out))
            change = self.c_LoudnessDb(out) - self.c_LoudnessDb(voice)
            assert QUIETEST_CHANGE_LU <= change <= LOUDEST_CHANGE_LU
            if reference != "flat":
                assert not np.allclose(out, voice)
        except Exception:
            raise
        finally:
            pass
