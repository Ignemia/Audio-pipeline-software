"""Log-mel filterbank: the one home of mel math for the ResonantVAD-CNN (runtime and training)."""

import numpy as np

from src.dsp_math.fft_engine import FftEngine
from src.dsp_math.sample_sanitizer import SampleSanitizer
from src.dsp_math.window_factory import WindowFactory


class MelFilterbank:
    """64-band log-mel (50 Hz - 8 kHz, HTK scale) of one Hann-windowed 512-sample frame at 16 kHz.

    Triangular filters are built once in mel space; m_process_into only windows, takes the power
    spectrum, multiplies by the filter matrix and applies a floored natural log.
    """

    DEFAULT_SAMPLE_RATE: int = 16000
    DEFAULT_N_FFT: int = 512
    DEFAULT_N_MELS: int = 64
    DEFAULT_F_MIN: float = 50.0
    DEFAULT_F_MAX: float = 8000.0
    LOG_FLOOR: float = 1e-10
    MEL_BREAK_HZ: float = 700.0
    MEL_SCALE: float = 2595.0

    def __init__(
        self,
        sample_rate: int = DEFAULT_SAMPLE_RATE,
        n_fft: int = DEFAULT_N_FFT,
        n_mels: int = DEFAULT_N_MELS,
        f_min: float = DEFAULT_F_MIN,
        f_max: float = DEFAULT_F_MAX,
    ) -> None:
        """Pre-compute the window and the (n_mels x n_fft/2+1) triangular filter matrix."""
        try:
            if n_mels <= 0 or n_fft <= 0 or not 0.0 <= f_min < f_max <= sample_rate / 2.0:
                raise ValueError("invalid mel filterbank geometry")
            self.__m_n_fft: int = n_fft
            self.__m_n_mels: int = n_mels
            self.__m_window: np.ndarray = WindowFactory.s_HannPeriodic(n_fft).astype(np.float32)
            self.__m_filters: np.ndarray = MelFilterbank.c_BuildFilters(
                sample_rate, n_fft, n_mels, f_min, f_max
            )
            self.__m_frame: np.ndarray = np.zeros(n_fft, dtype=np.float32)
            self.__m_power: np.ndarray = np.zeros(n_fft // 2 + 1, dtype=np.float64)
            self.__m_mel: np.ndarray = np.zeros(n_mels, dtype=np.float64)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize MelFilterbank: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_HzToMel(hz: float) -> float:
        """HTK mel value of a frequency in Hz."""
        try:
            return MelFilterbank.MEL_SCALE * float(
                np.log10(1.0 + hz / MelFilterbank.MEL_BREAK_HZ)
            )
        except Exception:
            return 0.0
        finally:
            pass

    @staticmethod
    def c_MelToHz(mel: np.ndarray) -> np.ndarray:
        """Inverse HTK mapping for an array of mel values."""
        try:
            return MelFilterbank.MEL_BREAK_HZ * (
                np.power(10.0, mel / MelFilterbank.MEL_SCALE) - 1.0
            )
        except Exception:
            return np.zeros_like(mel)
        finally:
            pass

    @staticmethod
    def c_BuildFilters(
        sample_rate: int, n_fft: int, n_mels: int, f_min: float, f_max: float
    ) -> np.ndarray:
        """Return the float64 triangular filter matrix, rows evenly spaced on the mel axis."""
        try:
            edges_mel = np.linspace(
                MelFilterbank.c_HzToMel(f_min), MelFilterbank.c_HzToMel(f_max), n_mels + 2
            )
            edges_hz = MelFilterbank.c_MelToHz(edges_mel)
            bins_hz = np.arange(n_fft // 2 + 1) * (sample_rate / n_fft)
            filters = np.zeros((n_mels, bins_hz.shape[0]), dtype=np.float64)
            for band in range(n_mels):
                low_hz, mid_hz, high_hz = edges_hz[band], edges_hz[band + 1], edges_hz[band + 2]
                rising = (bins_hz - low_hz) / (mid_hz - low_hz)
                falling = (high_hz - bins_hz) / (high_hz - mid_hz)
                filters[band] = np.maximum(0.0, np.minimum(rising, falling))
            return filters
        except Exception as exc:
            raise RuntimeError(f"Mel filter construction failed: {exc}") from exc
        finally:
            pass

    def m_get_band_count(self) -> int:
        """Return the number of mel bands."""
        try:
            return self.__m_n_mels
        except Exception:
            return 0
        finally:
            pass

    def m_get_frame_length(self) -> int:
        """Return the analysis frame length in samples."""
        try:
            return self.__m_n_fft
        except Exception:
            return 0
        finally:
            pass

    def m_process_into(self, frame: np.ndarray, out: np.ndarray) -> bool:
        """Write the log-mel vector of one frame into out (len >= n_mels); False on bad input."""
        try:
            if frame.shape[0] < self.__m_n_fft or out.shape[0] < self.__m_n_mels:
                return False
            np.multiply(frame[: self.__m_n_fft], self.__m_window, out=self.__m_frame)
            SampleSanitizer.s_SanitizeInto(self.__m_frame, self.__m_frame)
            spec = FftEngine.s_Rfft(self.__m_frame)
            np.abs(spec, out=self.__m_power)
            np.square(self.__m_power, out=self.__m_power)
            np.dot(self.__m_filters, self.__m_power, out=self.__m_mel)
            np.maximum(self.__m_mel, MelFilterbank.LOG_FLOOR, out=self.__m_mel)
            np.log(self.__m_mel, out=self.__m_mel)
            out[: self.__m_n_mels] = self.__m_mel
            return True
        except Exception:
            return False
        finally:
            pass
