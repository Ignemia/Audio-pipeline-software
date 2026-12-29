"""The peak between the samples, measured without any code of the limiter."""

import math

import numpy as np
from scipy import signal

from src.dsp_math import DspUnitConverter, TruePeakOversampler


class TruePeakProbe:
    """Resamples 16x with SciPy, so an error in the oversampler of the limiter shows up here."""

    FACTOR: int = 16
    # A recording that stops in the middle of a wave rings at the cut; nobody hears that part.
    CUT_SAMPLES: int = 16
    # The limiter looks at 4 points per sample (ITU-R BS.1770-4) and misses the top between them:
    # measured 0.08 dB for a loud voice and high tones, and up to 0.8 dB for test signals that
    # are strong right up to half the sample rate (overdriven white noise, a tone at the limit).
    UNDER_READING_DB: float = 0.15
    UNDER_READING_FULL_BAND_DB: float = 0.8
    BLOCK: int = 128

    @staticmethod
    def s_Db(sound: np.ndarray) -> float:
        """Return the highest level of the continuous wave in dBTP; silence is -inf."""
        try:
            if sound.shape[0] <= TruePeakProbe.CUT_SAMPLES:
                raise ValueError("the sound is too short to measure")
            wave = signal.resample_poly(sound.astype(np.float64), TruePeakProbe.FACTOR, 1)
            peak = float(np.max(np.abs(wave[: -TruePeakProbe.CUT_SAMPLES * TruePeakProbe.FACTOR])))
            return 20.0 * math.log10(peak) if peak > 0.0 else -math.inf
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_LimiterReadingDb(sound: np.ndarray) -> float:
        """Return the peak that the detector of the limiter itself finds, in dBTP."""
        try:
            detector = TruePeakOversampler()
            peaks = np.zeros(TruePeakProbe.BLOCK, dtype=np.float64)
            highest = 0.0
            for start in range(0, sound.shape[0], TruePeakProbe.BLOCK):
                part = sound[start : start + TruePeakProbe.BLOCK]
                count = part.shape[0]
                highest = max(highest, detector.m_detect_peaks_into(part, peaks[:count], count))
            return DspUnitConverter.s_LinearToDb(highest, floor_db=-120.0)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_AssertCeiling(
        sound: np.ndarray,
        ceiling_db: float,
        tolerance_db: float,
        under_reading_db: float = UNDER_READING_DB,
    ) -> bool:
        """The limiter holds what it measures, and the real wave is hardly above that."""
        try:
            own_reading = TruePeakProbe.s_LimiterReadingDb(sound)
            assert own_reading <= ceiling_db + tolerance_db, own_reading
            true_peak = TruePeakProbe.s_Db(sound)
            assert true_peak <= ceiling_db + max(tolerance_db, under_reading_db), true_peak
            return True
        except Exception:
            raise
        finally:
            pass
