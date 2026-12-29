"""Fractional-octave band powers of one FFT length."""

import numpy as np

from src.dsp_math.fft_engine import FftEngine
from src.dsp_math.window_factory import WindowFactory


class BandPowerAnalyzer:
    """Windows the newest samples and sums the FFT power of every band (DSP_SPECIFICATION 9)."""

    OCTAVE_RATIO: float = 10.0**0.3
    BAND_WIDTH_OCTAVES: float = 1.0 / 6.0
    MIN_BINS: float = 4.0

    def __init__(self, length: int, sample_rate: int, centers_hz: np.ndarray) -> None:
        """Precompute the window and where every band edge falls between the FFT bins."""
        try:
            if length < 2 or sample_rate <= 0:
                raise ValueError("length and sample_rate must be positive")
            self.__m_length: int = length
            self.__m_window: np.ndarray = WindowFactory.s_HannPeriodic(length)
            # A full-scale sine has the power 1 (0 dB), whatever the length.
            self.__m_scale: float = 4.0 / (length * float(np.sum(self.__m_window**2)))
            self.__m_windowed: np.ndarray = np.zeros(length, dtype=np.float64)
            self.__m_running_sum: np.ndarray = np.zeros(length // 2 + 2, dtype=np.float64)
            bin_hz = sample_rate / length
            half_width = self.OCTAVE_RATIO ** (self.BAND_WIDTH_OCTAVES / 2.0)
            half_bins = self.MIN_BINS / 2.0 * bin_hz
            low_hz = np.minimum(centers_hz / half_width, centers_hz - half_bins)
            high_hz = np.maximum(centers_hz * half_width, centers_hz + half_bins)
            self.__m_low_bin, self.__m_low_part = self.__m_locate(low_hz / bin_hz)
            self.__m_high_bin, self.__m_high_part = self.__m_locate(high_hz / bin_hz)
        except Exception as exc:
            raise RuntimeError(f"Failed initializing BandPowerAnalyzer: {exc}") from exc
        finally:
            pass

    def __m_locate(self, edge_bins: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Return the bin that holds each edge and how much of that bin lies below the edge."""
        try:
            # Bin k covers k - 0.5 to k + 0.5.
            position = np.clip(edge_bins + 0.5, 0.0, self.__m_length // 2 + 1)
            index = np.minimum(position.astype(np.int64), self.__m_length // 2)
            return index, position - index
        except Exception as exc:
            raise RuntimeError("Band edges cannot be located") from exc
        finally:
            pass

    def m_get_length(self) -> int:
        """Return how many samples one analysis needs."""
        try:
            return self.__m_length
        except Exception:
            return 0
        finally:
            pass

    def __m_sum_below(self, index: np.ndarray, part: np.ndarray) -> np.ndarray:
        """Return the power below each edge, splitting the bin the edge falls into."""
        try:
            below = self.__m_running_sum[index]
            return below + part * (self.__m_running_sum[index + 1] - below)
        except Exception as exc:
            raise RuntimeError("Band powers cannot be summed") from exc
        finally:
            pass

    def m_analyze_into(self, samples: np.ndarray, powers: np.ndarray) -> int:
        """Write the band powers of the newest samples and return the band count.

        Raises when there are too few samples or powers does not fit; powers then stays as it was.
        """
        try:
            if samples.shape[0] < self.__m_length:
                raise ValueError(f"{samples.shape[0]} samples, {self.__m_length} needed")
            if powers.shape != self.__m_low_bin.shape:
                raise ValueError(f"powers has {powers.shape}, not {self.__m_low_bin.shape}")
            np.multiply(samples[-self.__m_length :], self.__m_window, out=self.__m_windowed)
            spectrum = FftEngine.s_Rfft(self.__m_windowed)
            np.cumsum(spectrum.real**2 + spectrum.imag**2, out=self.__m_running_sum[1:])
            powers[:] = self.__m_sum_below(self.__m_high_bin, self.__m_high_part)
            powers -= self.__m_sum_below(self.__m_low_bin, self.__m_low_part)
            powers *= self.__m_scale
            return int(powers.shape[0])
        except Exception as exc:
            raise RuntimeError(f"Band powers cannot be measured: {exc}") from exc
        finally:
            pass
