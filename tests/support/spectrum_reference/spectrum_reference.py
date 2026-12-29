"""Expected bands and test signals of the live spectrum, derived without the production code."""

import numpy as np

from tests.support.tone_generator import ToneGenerator


class SpectrumReference:
    """Band layout from the specification (centres 1000 * G^(k/12), G = 10^0.3) and signals."""

    OCTAVE_RATIO: float = 10.0**0.3
    AUDIBLE_DB: float = -60.0
    FRAMES_NEEDED: int = 20  # audible pictures a band needs before its median says anything

    @classmethod
    def c_Centers(cls, rate: int) -> np.ndarray:
        """Centres from 20 Hz to 20 kHz whose 1/6-octave upper edge stays below half the rate."""
        try:
            centers = 1000.0 * cls.OCTAVE_RATIO ** (np.arange(-84, 72) / 12.0)
            upper = centers * cls.OCTAVE_RATIO ** (1.0 / 12.0)
            return centers[(centers >= 20.0) & (centers <= 20000.0) & (upper <= rate / 2.0)]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Nearest(centers: np.ndarray, frequency_hz: float) -> int:
        """Index of the band whose centre is closest to frequency_hz on a log scale."""
        try:
            return int(np.argmin(np.abs(np.log(centers / frequency_hz))))
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_BandLevels(
        cls, signal: np.ndarray, centers: np.ndarray, length: int, rate: int
    ) -> np.ndarray:
        """1/6-octave levels of the last length samples; a full-scale sine reads 0 dB."""
        try:
            window = 0.5 - 0.5 * np.cos(2.0 * np.pi * np.arange(length) / length)
            power = np.abs(np.fft.rfft(signal[-length:] * window)) ** 2
            power *= 4.0 / (length * np.sum(window**2))
            freqs = np.fft.rfftfreq(length, 1.0 / rate)
            step = freqs[1]
            levels = []
            for center in centers:
                low = center * cls.OCTAVE_RATIO ** (-1.0 / 12.0)
                high = center * cls.OCTAVE_RATIO ** (1.0 / 12.0)
                overlap = np.minimum(freqs + step / 2, high) - np.maximum(freqs - step / 2, low)
                levels.append(np.sum(power * np.clip(overlap / step, 0.0, 1.0)))
            return 10.0 * np.log10(np.maximum(levels, 1e-12))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Tone(frequency_hz: float, count: int, rate: int, phase: float = 0.7) -> np.ndarray:
        """A full-scale sine."""
        try:
            return ToneGenerator.s_Sine(frequency_hz, count, rate, phase=phase)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_PinkNoise(count: int, rate: int, seed: int) -> np.ndarray:
        """Noise with power proportional to 1/f, standard deviation 0.1."""
        try:
            spectrum = np.fft.rfft(np.random.default_rng(seed).standard_normal(count))
            freqs = np.fft.rfftfreq(count, 1.0 / rate)
            spectrum[1:] /= np.sqrt(freqs[1:])
            spectrum[0] = 0.0
            noise = np.fft.irfft(spectrum, count)
            return noise * (0.1 / np.std(noise))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_PeriodicNoise(period: int, repeats: int, seed: int) -> np.ndarray:
        """Flat noise that repeats every period samples, standard deviation 0.05."""
        try:
            phases = np.random.default_rng(seed).random(period // 2 + 1)
            spectrum = np.exp(2j * np.pi * phases)
            spectrum[0] = spectrum[-1] = 0.0
            noise = np.fft.irfft(spectrum, period)
            return np.tile(noise * (0.05 / np.std(noise)), repeats).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_MedianShift(before: np.ndarray, after: np.ndarray) -> np.ndarray:
        """After minus before in every band while the voice is audible there; NaN if it is not."""
        try:
            audible = before > SpectrumReference.AUDIBLE_DB
            shift = np.full(before.shape[1], np.nan)
            enough = np.sum(audible, axis=0) >= SpectrumReference.FRAMES_NEEDED
            for band in np.flatnonzero(enough):
                rows = audible[:, band]
                shift[band] = np.median(after[rows, band] - before[rows, band])
            return shift
        except Exception:
            raise
        finally:
            pass
