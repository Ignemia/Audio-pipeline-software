"""GCC-PHAT delay search that does one part of its work per hop."""

from collections.abc import Callable

import numpy as np

from src.dsp_math import DspPrimitiveConstants, FftEngine, LevelMeter
from src.dsp_nodes.aec.aec_constants import AecConstants


class GccPhatSearch:
    """Finds the delay between two stored signals, spread over several hops.

    The whole search in one hop is a load peak that a short block may not have time for.
    """

    def __init__(self) -> None:
        """Allocate the copies of both signals and the work arrays."""
        try:
            window = AecConstants.CORR_WINDOW_SAMPLES
            bins = AecConstants.CORR_FFT_SIZE // 2 + 1
            self.__m_speaker: np.ndarray = np.zeros(window, dtype=np.float32)
            self.__m_microphone: np.ndarray = np.zeros(window, dtype=np.float32)
            self.__m_squares: np.ndarray = np.zeros(AecConstants.CORR_FFT_SIZE, dtype=np.float32)
            self.__m_magnitude: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_speaker_spectrum: np.ndarray = np.zeros(bins, dtype=np.complex64)
            self.__m_cross_spectrum: np.ndarray = np.zeros(bins, dtype=np.complex64)
            self.__m_correlation: np.ndarray = np.zeros(
                AecConstants.CORR_FFT_SIZE, dtype=np.float32
            )
            self.__m_search_length: int = 0
            self.__m_peak: tuple[int, float] | None = None
            self.__m_parts: tuple[Callable[[], bool], ...] = (
                self.__m_transform_speaker,
                self.__m_transform_microphone,
                self.__m_multiply_spectra,
                self.__m_whiten,
                self.__m_correlate,
                self.__m_find_peak,
            )
            self.__m_next_part: int = len(self.__m_parts)  # nothing is running
        except Exception as exc:
            raise RuntimeError(f"Failed initializing GccPhatSearch: {exc}") from exc
        finally:
            pass

    def m_start(
        self, speaker: np.ndarray, microphone: np.ndarray, max_delay_samples: int
    ) -> bool:
        """Copy both signals, so that later sound does not change the result."""
        try:
            np.copyto(self.__m_speaker, speaker)
            np.copyto(self.__m_microphone, microphone)
            self.__m_search_length = min(max_delay_samples + 1, AecConstants.CORR_FFT_SIZE)
            self.__m_peak = None
            self.__m_next_part = 0
            return True
        except Exception as exc:
            raise RuntimeError(f"Delay search did not start: {exc}") from exc
        finally:
            pass

    def m_cancel(self) -> bool:
        """Drop a running search; False when none was running."""
        try:
            was_running = self.__m_next_part < len(self.__m_parts)
            self.__m_next_part = len(self.__m_parts)
            return was_running
        except Exception:
            return False
        finally:
            pass

    def m_advance(self) -> bool:
        """Do the next part of a running search; True on the hop that ends it."""
        try:
            if self.__m_next_part >= len(self.__m_parts):
                return False
            run_part = self.__m_parts[self.__m_next_part]
            self.__m_next_part += 1
            if not run_part():
                self.m_cancel()
            return self.__m_next_part >= len(self.__m_parts)
        except Exception as exc:
            self.m_cancel()
            raise RuntimeError(f"GCC-PHAT correlation failed: {exc}") from exc
        finally:
            pass

    def m_get_peak(self) -> tuple[int, float] | None:
        """Return lag and peak-to-sidelobe ratio of the ended search; None without a peak."""
        try:
            return self.__m_peak
        except Exception:
            return None
        finally:
            pass

    def __m_transform_speaker(self) -> bool:
        """Transform the speaker sound; False when it is too quiet to search in."""
        try:
            level = LevelMeter.s_Power(self.__m_speaker, scratch=self.__m_squares)
            if level < AecConstants.CORR_MIN_REF_ENERGY:
                return False
            FftEngine.s_Rfft(
                self.__m_speaker, n=AecConstants.CORR_FFT_SIZE, out=self.__m_speaker_spectrum
            )
            return True
        except Exception as exc:
            raise RuntimeError(f"Speaker spectrum failed: {exc}") from exc
        finally:
            pass

    def __m_transform_microphone(self) -> bool:
        """Transform the microphone sound."""
        try:
            FftEngine.s_Rfft(
                self.__m_microphone, n=AecConstants.CORR_FFT_SIZE, out=self.__m_cross_spectrum
            )
            return True
        except Exception as exc:
            raise RuntimeError(f"Microphone spectrum failed: {exc}") from exc
        finally:
            pass

    def __m_multiply_spectra(self) -> bool:
        """Turn the microphone spectrum into the cross spectrum and measure its bins."""
        try:
            speaker = self.__m_speaker_spectrum
            cross = self.__m_cross_spectrum
            np.conj(speaker, out=speaker)
            np.multiply(cross, speaker, out=cross)
            np.abs(cross, out=self.__m_magnitude)
            return True
        except Exception as exc:
            raise RuntimeError(f"Cross spectrum failed: {exc}") from exc
        finally:
            pass

    def __m_whiten(self) -> bool:
        """Give every bin of the cross spectrum the same weight, except nearly empty ones."""
        try:
            magnitude = self.__m_magnitude
            floor = (
                AecConstants.GCC_PHAT_MAG_FLOOR_FRAC * float(np.max(magnitude))
                + DspPrimitiveConstants.EPSILON
            )
            np.maximum(magnitude, floor, out=magnitude)
            np.divide(self.__m_cross_spectrum, magnitude, out=self.__m_cross_spectrum)
            return True
        except Exception as exc:
            raise RuntimeError(f"Spectrum whitening failed: {exc}") from exc
        finally:
            pass

    def __m_correlate(self) -> bool:
        """Transform the whitened spectrum back into the correlation over the delay."""
        try:
            FftEngine.s_Irfft(
                self.__m_cross_spectrum, n=AecConstants.CORR_FFT_SIZE, out=self.__m_correlation
            )
            return True
        except Exception as exc:
            raise RuntimeError(f"Correlation failed: {exc}") from exc
        finally:
            pass

    def __m_find_peak(self) -> bool:
        """Compare the highest value with the level around it; False without a peak."""
        try:
            search = self.__m_correlation[: self.__m_search_length]
            peak_idx = int(np.argmax(search))
            peak_val = float(search[peak_idx])
            if peak_val <= DspPrimitiveConstants.EPSILON:
                return False
            neighbourhood = AecConstants.CORR_NEIGHBORHOOD_SAMPLES
            peak_start = max(0, peak_idx - neighbourhood)
            peak_end = min(self.__m_search_length, peak_idx + neighbourhood + 1)
            squares = self.__m_squares
            sq_sum = LevelMeter.s_Energy(search, scratch=squares) - LevelMeter.s_Energy(
                search[peak_start:peak_end], scratch=squares
            )
            count_other = max(1, self.__m_search_length - (peak_end - peak_start))
            noise_rms = LevelMeter.s_RmsOfEnergy(
                sq_sum, count_other, min_power=DspPrimitiveConstants.EPSILON
            )
            self.__m_peak = (peak_idx, peak_val / noise_rms)
            return True
        except Exception as exc:
            raise RuntimeError(f"Correlation peak failed: {exc}") from exc
        finally:
            pass
