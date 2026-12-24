"""The live spectrum and the equalizer on the recorded voices in tests/samples."""

import numpy as np
import pytest

from src.dsp_nodes.eq import EqNode
from src.dsp_nodes.eq.eq_preset_catalog import EqPresetCatalog
from tests.support.eq_probe import EqProbe
from tests.support.sample_audio import SampleAudio
from tests.support.sample_audio_constants import SampleAudioConstants
from tests.support.spectrum_reference import SpectrumReference as Ref
from tests.support.spectrum_rig import SpectrumRig

RATE = SampleAudioConstants.RATE
CLEAN = SampleAudioConstants.CLEAN_NAMES
ALL_VOICES = CLEAN + SampleAudioConstants.NOISY_NAMES
CLIP_S = 8.0
SETTLE_FRAMES = 15  # the collected audio is complete and the first rise is over
AUDIBLE_DB = -60.0
FRAMES_NEEDED = 20  # a band needs this many audible pictures before its median says anything
# Deeper than this, and a quarter octave next to it, the analyser's window reads the louder
# neighbouring bands and not the curve itself.
CUT_DB = -10.0
SKIRT_RATIO = 2.0**0.25


class TestSpectrumVoiceSamples:
    """Three speakers, each recorded clean and with noise."""

    @staticmethod
    def c_Pictures(rig: SpectrumRig, signal: np.ndarray) -> tuple[np.ndarray, ...]:
        """Play signal; return the band centres and the levels before and after, per picture."""
        try:
            assert rig.m_service.m_start()
            frames = rig.m_play(signal)[SETTLE_FRAMES:]
            assert all(frame.m_active for frame in frames)
            before = np.array([frame.m_before_db for frame in frames])
            return frames[0].m_freqs_hz, before, np.array([f.m_after_db for f in frames])
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_MedianShift(before: np.ndarray, after: np.ndarray) -> np.ndarray:
        """After minus before in every band while the voice is audible there; NaN if it is not."""
        try:
            audible = before > AUDIBLE_DB
            shift = np.full(before.shape[1], np.nan)
            for band in np.flatnonzero(np.sum(audible, axis=0) >= FRAMES_NEEDED):
                rows = audible[:, band]
                shift[band] = np.median(after[rows, band] - before[rows, band])
            return shift
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("name", ALL_VOICES)
    def test_levels_match_an_independent_measurement(self, name: str) -> None:
        """Eight moments of every recording read the same as a direct calculation (0.1 dB)."""
        try:
            voice = SampleAudio.s_Named(name, 17.0)
            for start_s in range(1, 17, 2):
                start, end = start_s * RATE, start_s * RATE + 9600
                rig = SpectrumRig()
                assert rig.m_service.m_start()
                rig.m_process(voice[start:end])
                frame = rig.m_frame()
                freqs = frame.m_freqs_hz
                # Between these two regions both FFT lengths are blended.
                for region, length in (
                    ((freqs > 210) & (freqs < 1100), 8192),
                    (freqs > 2350, 2048),
                ):
                    expected = Ref.c_BandLevels(voice[:end], freqs[region], length, RATE)
                    assert np.max(np.abs(frame.m_before_db[region] - expected)) <= 0.1
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("name", CLEAN)
    def test_voice_harmonics_are_visible(self, name: str) -> None:
        """In clearly voiced moments the first three harmonics stand above the gaps between them."""
        try:
            voice = SampleAudio.s_Named(name, CLIP_S)
            rig = SpectrumRig()
            assert rig.m_service.m_start()
            step, window = RATE // 10, 4096
            shortest, longest = RATE // 400, RATE // 70  # pitch periods of a voice in samples
            shown: list[bool] = []
            for start in range(0, voice.shape[0] - step + 1, step):
                rig.m_process(voice[start : start + step])
                levels, freqs = rig.m_frame().m_before_db, Ref.c_Centers(RATE)
                recent = voice[max(0, start + step - window) : start + step].astype(np.float64)
                spectrum = np.abs(np.fft.rfft(recent, 4 * window)) ** 2
                similarity = np.fft.irfft(spectrum)[:longest]
                similarity /= (similarity[0] + 1e-12) * (1.0 - np.arange(longest) / window)
                period = shortest + int(np.argmax(similarity[shortest:]))
                if similarity[period] < 0.9 or np.mean(recent**2) < 1e-3:
                    continue
                for harmonic in (1, 2, 3):
                    peak = Ref.s_Nearest(freqs, harmonic * RATE / period)
                    gap = Ref.s_Nearest(freqs, (harmonic + 0.5) * RATE / period)
                    shown.append(bool(np.max(levels[peak - 1 : peak + 2]) > levels[gap]))
            assert len(shown) >= 24
            assert np.mean(shown) >= 0.8
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("preset", EqPresetCatalog.s_References())
    @pytest.mark.parametrize("name", ALL_VOICES)
    def test_presets_move_the_voice_by_the_shown_curve(self, name: str, preset: str) -> None:
        """After minus before follows the actual-response line of the popup within 1 dB.

        Below 200 Hz a band is as wide as the distance between a voice's harmonics, so where the
        energy lies inside it decides the difference on a steep curve. Where the curve cuts
        deeply (the walkie talkie) the voice only has to read as cut, and the steep edge
        beside the cut is left out.
        """
        try:
            node = EqNode(sample_rate=RATE)
            assert node.m_apply_preset(preset).m_is_ok()
            report = node.m_get_response_curve().m_get_data()
            assert report is not None
            freqs, before, after = self.c_Pictures(
                SpectrumRig(node), SampleAudio.s_Named(name, CLIP_S)
            )
            drawn_hz = np.asarray(report["freqs_hz"], dtype=np.float64)
            drawn_db = np.asarray(report["response_db"], dtype=np.float64)
            drawn = np.interp(np.log(freqs), np.log(drawn_hz), drawn_db)
            shift = self.c_MedianShift(before, after)
            measured = (freqs >= 200.0) & ~np.isnan(shift)
            lowest_near = np.array(
                [
                    np.min(
                        drawn_db[(drawn_hz >= hz / SKIRT_RATIO) & (drawn_hz <= hz * SKIRT_RATIO)]
                    )
                    for hz in freqs
                ]
            )
            checked, cut = measured & (lowest_near > CUT_DB), measured & (drawn <= CUT_DB)
            assert np.sum(checked) >= 30
            assert np.max(np.abs(shift[checked] - drawn[checked])) <= 1.0
            assert np.all(shift[cut] <= CUT_DB + 1.0)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("name", ALL_VOICES)
    def test_removed_low_bands_vanish_and_the_rest_stays(self, name: str) -> None:
        """With the three lowest points removed: at least 40 dB down there, unchanged above."""
        try:
            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), [-18.0] * 3 + [0.0] * 7)
            freqs, before, after = self.c_Pictures(
                SpectrumRig(node), SampleAudio.s_Named(name, CLIP_S)
            )
            shift = self.c_MedianShift(before, after)
            low = (freqs < 120.0) & ~np.isnan(shift)
            high = (freqs > 400.0) & ~np.isnan(shift)
            assert np.sum(low) >= 3 and np.sum(high) >= 30
            assert np.max(shift[low]) <= -40.0
            assert np.max(np.abs(shift[high])) <= 0.3
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("name", ALL_VOICES)
    def test_flat_equalizer_shows_one_line(self, name: str) -> None:
        """A flat curve leaves both sides identical, and speech never falls faster than set."""
        try:
            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), [0.0] * 10)
            _, before, after = self.c_Pictures(SpectrumRig(node), SampleAudio.s_Named(name, CLIP_S))
            assert np.array_equal(before, after)
            assert np.max(before) <= 0.0
            assert np.max(-np.diff(before, axis=0)) <= 35.0 * SpectrumRig.FRAME_S + 0.01
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("clean", "noisy"), list(zip(CLEAN, SampleAudioConstants.NOISY_NAMES, strict=True))
    )
    def test_background_noise_shows_in_the_pauses(self, clean: str, noisy: str) -> None:
        """In the quietest fifth the noisy twin reads higher, by more than while speaking."""
        try:
            means = [
                np.mean(self.c_Pictures(SpectrumRig(), SampleAudio.s_Named(name, 20.0))[1], axis=1)
                for name in (clean, noisy)
            ]
            pause = means[0] < np.percentile(means[0], 20.0)
            added = means[1] - means[0]
            assert np.mean(added[pause]) >= 4.0
            assert np.mean(added[pause]) > np.mean(added[~pause]) + 2.0
        except Exception:
            raise
        finally:
            pass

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
