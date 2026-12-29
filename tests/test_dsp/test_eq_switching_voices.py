"""Switching equalizer curves while the recorded voices in tests/samples speak."""

import numpy as np
import pytest

from tests.support.eq_probe import EqProbe
from tests.support.sample_audio import SampleAudio
from tests.support.sample_audio_constants import SampleAudioConstants

ALL_VOICES = SampleAudioConstants.CLEAN_NAMES + SampleAudioConstants.NOISY_NAMES


class TestEqSwitchingOnVoices:
    """A curve change in the middle of speech never makes a bang."""

    @pytest.mark.parametrize("name", ALL_VOICES)
    def test_switching_curves_while_speaking_never_bangs(self, name: str) -> None:
        """Every 0.4 s another curve: never louder than the loudest of them within 10 ms."""
        try:
            voice = SampleAudio.s_Named(name, 5.0)
            bands = list(EqProbe.BANDS_10)
            rng = np.random.default_rng(1)
            curves = [
                [float(gain) for gain in rng.choice([-18.0, -6.0, 0.0, 6.0, 12.0], len(bands))]
                for _ in range(6)
            ]
            steady = [EqProbe.c_Run(EqProbe.c_Configured(bands, curve), voice) for curve in curves]
            loudest = np.max(np.abs(steady), axis=0)
            node = EqProbe.c_Configured(bands, curves[0])
            hold = 150 * EqProbe.BLOCK
            switched = []
            for index, start in enumerate(range(0, voice.shape[0], hold)):
                batch = EqProbe.s_Params(bands, curves[index % len(curves)])
                assert node.m_apply_parameter_batch(batch, mode=node.m_config_mode).m_is_ok()
                switched.append(EqProbe.c_Run(node, voice[start : start + hold]))
            reach = np.lib.stride_tricks.sliding_window_view(np.pad(loudest, 480, "edge"), 961)
            allowed = 1.1 * np.max(reach, axis=1) + 1e-3
            assert np.all(np.abs(np.concatenate(switched)) <= allowed)
        except Exception:
            raise
        finally:
            pass
