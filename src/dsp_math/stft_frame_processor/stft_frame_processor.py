"""STFT analysis and COLA synthesis, sqrt-Hann unless another window is given."""

import numpy as np

from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants
from src.dsp_math.fft_engine import FftEngine
from src.dsp_math.window_factory import WindowFactory


class StftFrameProcessor:
    """Pre-allocated STFT analyzer and COLA synthesizer; the caller picks size and window."""

    def __init__(
        self,
        fft_size: int = DspPrimitiveConstants.DEFAULT_STFT_SIZE,
        hop_size: int = DspPrimitiveConstants.DEFAULT_STFT_HOP,
    ) -> None:
        """Initialize STFT window, history, and overlap-add buffers."""
        try:
            self.__m_fft_size: int = fft_size
            self.__m_hop_size: int = hop_size
            self.__m_win: np.ndarray = np.ones(fft_size, dtype=np.float32)
            self.__m_synthesis: np.ndarray = self.__m_win
            self.__m_in_hist: np.ndarray = np.zeros(fft_size, dtype=np.float32)
            self.__m_frame_buf: np.ndarray = np.zeros(fft_size, dtype=np.float32)
            self.__m_ola_acc: np.ndarray = np.zeros(fft_size, dtype=np.float32)
            self.__m_spectrum: np.ndarray = np.zeros(fft_size // 2 + 1, dtype=np.complex64)
            self.__m_cola_inv_scale: float = DspPrimitiveConstants.COLA_DEFAULT_SCALE
            if not self.m_configure(fft_size=fft_size, hop_size=hop_size):
                raise ValueError(f"Invalid FFT size {fft_size} or hop {hop_size}")
        except Exception as exc:
            raise RuntimeError("Failed to initialize StftFrameProcessor") from exc
        finally:
            pass

    def m_configure(
        self,
        fft_size: int = DspPrimitiveConstants.DEFAULT_STFT_SIZE,
        hop_size: int = DspPrimitiveConstants.DEFAULT_STFT_HOP,
        window: np.ndarray | None = None,
        is_exact: bool = False,
    ) -> bool:
        """Set the window (periodic sqrt-Hann when None) and the COLA normalization.

        is_exact divides every sample by its own window sum, for windows and hops whose sum is
        not constant (a Hann window used twice, or a hop that does not divide the frame).
        """
        try:
            n_fft = max(DspPrimitiveConstants.MIN_STFT_SIZE, fft_size)
            hop = max(1, min(n_fft // 2, hop_size))
            self.__m_fft_size = n_fft
            self.__m_hop_size = hop
            if window is None:
                win_sq = WindowFactory.s_HannPeriodic(n_fft).astype(np.float64)
                self.__m_win = np.sqrt(np.maximum(DspConstants.ZERO, win_sq)).astype(np.float32)
            else:
                if window.shape != (n_fft,):
                    return False
                win_sq = np.square(window.astype(np.float64))
                self.__m_win = window.astype(np.float32)
            self.__m_in_hist = np.zeros(n_fft, dtype=np.float32)
            self.__m_frame_buf = np.zeros(n_fft, dtype=np.float32)
            self.__m_ola_acc = np.zeros(n_fft, dtype=np.float32)
            self.__m_spectrum = np.zeros(n_fft // 2 + 1, dtype=np.complex64)
            self.__m_synthesis = self.__m_win
            if is_exact:
                return self.__m_set_exact_synthesis(win_sq, hop)
            return self.__m_set_mean_cola(win_sq, hop)
        except Exception:
            return False
        finally:
            pass

    def __m_set_exact_synthesis(self, squared_window: np.ndarray, hop: int) -> bool:
        """Divide the synthesis window by the window sum of each sample."""
        try:
            total = StftFrameProcessor.c_OverlapSum(squared_window, hop)
            self.__m_synthesis = (self.__m_win / total).astype(np.float32)
            self.__m_cola_inv_scale = DspConstants.UNITY
            return True
        except Exception as exc:
            raise RuntimeError("STFT exact synthesis failed") from exc
        finally:
            pass

    def __m_set_mean_cola(self, squared_window: np.ndarray, hop: int) -> bool:
        """Scale the whole output by the inverse of the mean window sum."""
        try:
            overlap_sum = np.zeros(hop, dtype=np.float64)
            for offset in range(0, squared_window.shape[0], hop):
                overlap_sum += squared_window[offset : offset + hop]
            mean_cola = float(np.mean(overlap_sum))
            self.__m_cola_inv_scale = (
                DspConstants.UNITY / mean_cola
                if mean_cola > DspPrimitiveConstants.EPSILON
                else DspPrimitiveConstants.COLA_DEFAULT_SCALE
            )
            return True
        except Exception as exc:
            raise RuntimeError("STFT COLA scale failed") from exc
        finally:
            pass

    @staticmethod
    def c_OverlapSum(squared_window: np.ndarray, hop: int) -> np.ndarray:
        """Return, for each sample of a frame, the sum of all windows that cover it."""
        try:
            size = squared_window.shape[0]
            total = squared_window.astype(np.float64)
            for offset in range(hop, size, hop):
                total[offset:] += squared_window[:-offset]
                total[:-offset] += squared_window[offset:]
            return np.maximum(total, DspPrimitiveConstants.EPSILON)
        except Exception as exc:
            raise RuntimeError("StftFrameProcessor.c_OverlapSum failed") from exc
        finally:
            pass

    def m_get_fft_size(self) -> int:
        """Return STFT frame size in samples."""
        try:
            return self.__m_fft_size
        except Exception:
            return DspPrimitiveConstants.DEFAULT_STFT_SIZE
        finally:
            pass

    def m_get_hop_size(self) -> int:
        """Return hop increment in samples."""
        try:
            return self.__m_hop_size
        except Exception:
            return DspPrimitiveConstants.DEFAULT_STFT_HOP
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear analysis history and OLA accumulator."""
        try:
            self.__m_in_hist.fill(DspConstants.ZERO)
            self.__m_frame_buf.fill(DspConstants.ZERO)
            self.__m_ola_acc.fill(DspConstants.ZERO)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_analyze_block(self, hop_in: np.ndarray) -> np.ndarray:
        """Slide hop_in into history window and compute complex rfft spectrum.

        The spectrum stands in a work array of this object: the next call overwrites it.
        """
        try:
            if hop_in is None:
                return np.empty(0, dtype=np.complex128)
            hop = self.__m_hop_size
            n_fft = self.__m_fft_size
            keep = n_fft - hop
            self.__m_in_hist[:keep] = self.__m_in_hist[hop:]
            self.__m_in_hist[keep:] = hop_in[:hop]
            np.multiply(self.__m_in_hist, self.__m_win, out=self.__m_frame_buf)
            return FftEngine.s_Rfft(self.__m_frame_buf, out=self.__m_spectrum)
        except Exception as exc:
            raise RuntimeError("StftFrameProcessor.m_analyze_block failed") from exc
        finally:
            pass

    def m_synthesize_block(self, spectrum: np.ndarray, hop_out: np.ndarray) -> int:
        """Inverse-FFT spectrum, window, overlap-add, and emit hop_size samples."""
        try:
            if spectrum is None or hop_out is None:
                return 0
            hop = self.__m_hop_size
            n_fft = self.__m_fft_size
            keep = n_fft - hop
            FftEngine.s_Irfft(spectrum, n=n_fft, out=self.__m_frame_buf)
            self.__m_frame_buf *= self.__m_synthesis
            self.__m_ola_acc += self.__m_frame_buf
            np.multiply(
                self.__m_ola_acc[:hop],
                np.float32(self.__m_cola_inv_scale),
                out=hop_out[:hop],
            )
            self.__m_ola_acc[:keep] = self.__m_ola_acc[hop:]
            self.__m_ola_acc[keep:] = DspConstants.ZERO
            return hop
        except Exception as exc:
            raise RuntimeError("StftFrameProcessor.m_synthesize_block failed") from exc
        finally:
            pass
