"""RTA-R1, R2, R3, R8 and R12: band levels of one and of two blended FFT lengths."""

from itertools import pairwise

import numpy as np
import pytest

from src.dsp_math import BandPowerAnalyzer, BlendedBandAnalyzer
from tests.support.sample_audio import SampleAudio
from tests.support.spectrum_reference import SpectrumReference as Ref

RATES = (8000, 16000, 44100, 48000, 96000, 192000)
FLOOR_DB = -120.0


class TestBandPowerAnalyzer:
    """Levels measured on known signals; expected bands come from SpectrumReference."""

    @staticmethod
    def c_Levels(analyzer: BlendedBandAnalyzer, samples: np.ndarray) -> np.ndarray:
        """Analyse the newest samples and return the band levels."""
        try:
            levels = np.zeros(analyzer.m_get_centers_hz().shape[0])
            assert analyzer.m_analyze_into(samples, levels) == levels.shape[0]
            return levels
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("rate", RATES)
    def test_r8_bands_stop_below_half_the_rate(self, rate: int) -> None:
        """RTA-R8: exactly the bands whose upper edge fits below Nyquist exist."""
        try:
            analyzer = BlendedBandAnalyzer(rate)
            expected = Ref.c_Centers(rate)
            assert analyzer.m_get_centers_hz().shape == expected.shape
            assert np.allclose(analyzer.m_get_centers_hz(), expected, rtol=1e-12)
            assert expected[-1] * Ref.OCTAVE_RATIO ** (1.0 / 12.0) <= rate / 2.0
            # Both lengths are powers of two that last about as long as 8192 samples at 48 kHz.
            length = analyzer.m_get_history_length()
            assert length & (length - 1) == 0
            assert 0.7 <= (length / rate) / (8192 / 48000) <= 1.42
        except Exception:
            raise
        finally:
            pass

    def test_band_range_follows_the_two_limit_constants(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """LOWEST_HZ and HIGHEST_HZ alone decide how far the bands reach."""
        try:
            monkeypatch.setattr(BlendedBandAnalyzer, "LOWEST_HZ", 2.0)
            monkeypatch.setattr(BlendedBandAnalyzer, "HIGHEST_HZ", 90000.0)
            centers = BlendedBandAnalyzer.c_Centers(384000)
            assert centers[0] < 2.2
            assert centers[-1] > 80000.0
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("rate", RATES)
    def test_r1_full_scale_sine_reads_zero_db(self, rate: int) -> None:
        """RTA-R1: 0 +-0.5 dB in the band of the tone or the next one, and nowhere above."""
        try:
            analyzer = BlendedBandAnalyzer(rate)
            centers = Ref.c_Centers(rate)
            count = analyzer.m_get_history_length()
            readings: list[float] = []
            highest = -np.inf
            for frequency in np.geomspace(40.0, min(18000.0, centers[-1]), 500):
                levels = self.c_Levels(analyzer, Ref.s_Tone(frequency, count, rate))
                nearest = Ref.s_Nearest(centers, frequency)
                readings.append(float(levels[max(0, nearest - 1) : nearest + 2].max()))
                highest = max(highest, float(levels.max()))
            assert min(readings) >= -0.5 and max(readings) <= 0.5
            assert highest <= 0.5
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("amplitudes", [(0.3, 0.3, 0.3), (0.5, 0.25, 0.125)])
    def test_r2_harmonics_of_a_low_voice_stay_apart(
        self, amplitudes: tuple[float, float, float]
    ) -> None:
        """RTA-R2: at least 20 dB dips between the harmonics 100, 200 and 300 Hz."""
        try:
            analyzer = BlendedBandAnalyzer(48000)
            centers = analyzer.m_get_centers_hz()
            count = analyzer.m_get_history_length()
            voice = sum(
                amplitude * Ref.s_Tone(100.0 * harmonic, count, 48000, float(harmonic))
                for harmonic, amplitude in enumerate(amplitudes, start=1)
            )
            levels = self.c_Levels(analyzer, np.asarray(voice))
            peaks = [Ref.s_Nearest(centers, hz) for hz in (100.0, 200.0, 300.0)]
            for low, high in pairwise(peaks):
                assert min(levels[low], levels[high]) - levels[low : high + 1].min() >= 20.0
        except Exception:
            raise
        finally:
            pass

    def test_r3_pink_noise_is_flat(self) -> None:
        """RTA-R3: the 30 s average varies at most 1.5 dB from 200 Hz to 18 kHz."""
        try:
            analyzer = BlendedBandAnalyzer(48000)
            count = analyzer.m_get_history_length()
            noise = Ref.s_PinkNoise(48000 * 30, 48000, 3)
            total = np.zeros(analyzer.m_get_centers_hz().shape[0])
            starts = range(0, noise.shape[0] - count + 1, 4096)
            for start in starts:
                total += 10.0 ** (self.c_Levels(analyzer, noise[start : start + count]) / 10.0)
            average = 10.0 * np.log10(total / len(starts))
            centers = analyzer.m_get_centers_hz()
            span = average[(centers >= 200.0) & (centers <= 18000.0)]
            assert np.ptp(span) <= 1.5
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_JoinExcess(cls) -> float:
        """Median step on speech at the join (1 to 2.5 kHz) above that of a typical band pair."""
        try:
            analyzer = BlendedBandAnalyzer(48000)
            count = analyzer.m_get_history_length()
            speech = SampleAudio.s_Full()
            steps = []
            for start in range(0, speech.shape[0] - count, 2400):
                frame = speech[start : start + count]
                if np.sqrt(np.mean(frame**2)) >= 0.01:
                    steps.append(np.abs(np.diff(cls.c_Levels(analyzer, frame))))
            assert len(steps) > 100
            per_pair = np.median(np.asarray(steps), axis=0)
            centers = analyzer.m_get_centers_hz()
            join = (centers[:-1] >= 1000.0) & (centers[1:] <= 2600.0)
            return float(per_pair[join].max() - np.median(per_pair))
        except Exception:
            raise
        finally:
            pass

    def test_r12_no_visible_join_on_speech(self) -> None:
        """RTA-R12: the join steps at most 1.5 dB more than a typical band pair."""
        try:
            assert self.c_JoinExcess() <= 1.5
        except Exception:
            raise
        finally:
            pass

    def test_r12_measure_sees_a_hard_switch(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """RTA-R12 counter-check: switching at 1.6 kHz without a blend breaks the limit."""
        try:
            monkeypatch.setattr(BlendedBandAnalyzer, "BLEND_START_HZ", 1600.0)
            monkeypatch.setattr(BlendedBandAnalyzer, "BLEND_OCTAVES", 1e-9)
            assert self.c_JoinExcess() > 1.5
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("rate", RATES)
    def test_silence_reads_the_floor(self, rate: int) -> None:
        """Digital silence is -120 dB in every band."""
        try:
            analyzer = BlendedBandAnalyzer(rate)
            silence = np.zeros(analyzer.m_get_history_length(), dtype=np.float32)
            assert np.all(self.c_Levels(analyzer, silence) == FLOOR_DB)
        except Exception:
            raise
        finally:
            pass

    def test_too_short_input_or_wrong_output_raises(self) -> None:
        """Nothing is written when the history is too short or the result array does not fit."""
        try:
            blended = BlendedBandAnalyzer(48000)
            levels = np.full(blended.m_get_centers_hz().shape[0], 7.0)
            short = np.ones(blended.m_get_history_length() - 1)
            with pytest.raises(RuntimeError, match="8191 samples, 8192 needed"):
                blended.m_analyze_into(short, levels)
            with pytest.raises(RuntimeError):
                blended.m_analyze_into(np.ones(8192), levels[:-1])
            assert np.all(levels == 7.0)
            single = BandPowerAnalyzer(2048, 48000, np.asarray([1000.0]))
            power = np.full(1, 7.0)
            with pytest.raises(RuntimeError):
                single.m_analyze_into(np.ones(2047), power)
            assert power[0] == 7.0
            with pytest.raises(RuntimeError):
                single.m_analyze_into(np.ones(2048), np.zeros(2))
        except Exception:
            raise
        finally:
            pass

    def test_only_the_newest_samples_count(self) -> None:
        """Older samples beyond the FFT length do not change the result."""
        try:
            single = BandPowerAnalyzer(2048, 48000, np.asarray([1000.0]))
            tone = Ref.s_Tone(1000.0, 2048, 48000)
            alone, preceded = np.zeros(1), np.zeros(1)
            assert single.m_analyze_into(tone, alone) == 1
            loud = np.random.default_rng(1).standard_normal(4096)
            assert single.m_analyze_into(np.concatenate([loud, tone]), preceded) == 1
            assert alone[0] == preceded[0] and abs(10.0 * np.log10(alone[0])) <= 0.5
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("bad", [(1, 48000), (2048, 0)])
    def test_impossible_setup_raises(self, bad: tuple[int, int]) -> None:
        """A length or rate that cannot work is refused at construction."""
        try:
            with pytest.raises(RuntimeError):
                BandPowerAnalyzer(bad[0], bad[1], np.asarray([1000.0]))
            with pytest.raises(RuntimeError):
                BlendedBandAnalyzer(0)
        except Exception:
            raise
        finally:
            pass
