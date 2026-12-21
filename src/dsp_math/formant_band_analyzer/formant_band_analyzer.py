"""Turns 32 ms of audio into 16 formant-band levels above each band's own noise floor."""

import numpy as np

from src.dsp_math.fft_engine import FftEngine
from src.dsp_math.formant_band_constants import FormantBandConstants as K
from src.dsp_math.sub_window_minimum import SubWindowMinimum
from src.dsp_math.window_factory import WindowFactory


class FormantBandAnalyzer:
    """Log of the cubed-average magnitude per band, minus a slowly tracked floor.

    Per band: L = log(cbrt(mean(m^3)) + eps) over 10 interpolated magnitudes m. The floor is the
    running minimum of L smoothed over 3 hops. The output L - floor does not depend on loudness.
    The app and the training tools use this same class, so their inputs cannot drift apart.
    """

    def __init__(self) -> None:
        """Pre-compute the window and where the band points fall between the FFT bins."""
        try:
            points = np.array(
                [np.linspace(low, high, K.POINTS_PER_BAND) for low, high in K.BAND_EDGES_HZ]
            )
            position = points * K.FFT_SIZE / K.SAMPLE_RATE
            self.__m_bin_below: np.ndarray = np.floor(position).astype(np.intp)
            self.__m_fraction: np.ndarray = position - self.__m_bin_below
            self.__m_bands: int = len(K.BAND_EDGES_HZ)
            window = WindowFactory.s_HannPeriodic(K.FRAME_SAMPLES).astype(np.float64)
            self.__m_window: np.ndarray = window / K.FRAME_SAMPLES
            self.__m_padded: np.ndarray = np.zeros(K.FFT_SIZE, dtype=np.float64)
            self.__m_recent: np.ndarray = np.zeros((K.SMOOTH_HOPS, self.__m_bands))
            self.__m_floor: SubWindowMinimum = SubWindowMinimum(self.__m_bands)
            self.__m_primed: bool = False
        except Exception as exc:
            raise RuntimeError("Failed to initialize FormantBandAnalyzer") from exc
        finally:
            pass

    def m_get_band_count(self) -> int:
        """Return the number of bands (16)."""
        try:
            return self.__m_bands
        except Exception:
            return 0
        finally:
            pass

    def m_get_frame_length(self) -> int:
        """Return the analysis frame length in samples (512)."""
        try:
            return K.FRAME_SAMPLES
        except Exception:
            return 0
        finally:
            pass

    def m_process_into(self, frame: np.ndarray, out: np.ndarray) -> bool:
        """Write the 12 floor-relative levels of one frame; False on short or non-finite input.

        A completely silent frame (all zeros) counts as "at the floor" and does not lower it, so
        a stream that starts with zeros does not make the first room noise look loud.
        """
        try:
            if frame.shape[0] < K.FRAME_SAMPLES or out.shape[0] < self.__m_bands:
                return False
            samples = frame[: K.FRAME_SAMPLES]
            if not np.isfinite(samples).all():
                return False
            if not samples.any():
                out[: self.__m_bands] = 0.0
                return True
            level = self.__m_band_levels(samples)
            if not self.__m_primed:
                self.__m_recent[:] = level
                self.__m_floor.m_reset()
                self.__m_floor.m_prime(level)
                self.__m_primed = True
            self.__m_recent[:-1] = self.__m_recent[1:]
            self.__m_recent[-1] = level
            self.__m_floor.m_update(self.__m_recent.mean(axis=0), K.FLOOR_SUB_WINDOW_HOPS)
            out[: self.__m_bands] = level - self.__m_floor.m_get_minimum()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_band_levels(self, samples: np.ndarray) -> np.ndarray:
        """Return the log cubed-average magnitude of every band."""
        try:
            np.multiply(samples, self.__m_window, out=self.__m_padded[: K.FRAME_SAMPLES])
            magnitude = np.abs(FftEngine.s_Rfft(self.__m_padded))
            below = magnitude[self.__m_bin_below]
            above = magnitude[self.__m_bin_below + 1]
            points = below + (above - below) * self.__m_fraction
            power_mean = np.mean(points**K.MEAN_POWER, axis=1) ** (1.0 / K.MEAN_POWER)
            return np.log(power_mean + K.LOG_EPS)
        except Exception:
            raise
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget the floor and the smoothing history."""
        try:
            self.__m_primed = False
            return self.__m_floor.m_reset()
        except Exception:
            return False
        finally:
            pass
