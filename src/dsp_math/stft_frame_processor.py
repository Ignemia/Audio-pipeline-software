"""sqrt-Hann STFT analysis and COLA synthesis."""


import numpy as np

from src.dsp_math.constants import DspConstants
from src.dsp_math.fft_engine import FftEngine
from src.dsp_math.window_factory import WindowFactory
from src.dsp_math.primitive_constants import DspPrimitiveConstants


class StftFrameProcessor:
    """Pre-allocated 512-pt sqrt-Hann STFT analyzer and 75%-overlap COLA synthesizer."""

    def __init__(
        self,
        fft_size: int = DspPrimitiveConstants.DEFAULT_STFT_SIZE,
        hop_size: int = DspPrimitiveConstants.DEFAULT_STFT_HOP,
    ) -> None:
        self._fft_size: int = fft_size
        self._hop_size: int = hop_size
        self._win: np.ndarray = np.ones(fft_size, dtype=np.float32)
        self._in_hist: np.ndarray = np.zeros(fft_size, dtype=np.float32)
        self._frame_buf: np.ndarray = np.zeros(fft_size, dtype=np.float32)
        self._ola_acc: np.ndarray = np.zeros(fft_size, dtype=np.float32)
        self._cola_inv_scale: float = DspPrimitiveConstants.COLA_DEFAULT_SCALE
        self.configure(fft_size=fft_size, hop_size=hop_size)

    def configure(
        self,
        fft_size: int = DspPrimitiveConstants.DEFAULT_STFT_SIZE,
        hop_size: int = DspPrimitiveConstants.DEFAULT_STFT_HOP,
    ) -> bool:
        """Configure periodic sqrt-Hann window and exact COLA normalization factor."""
        n_fft = max(DspPrimitiveConstants.MIN_STFT_SIZE, int(fft_size))
        hop = max(1, min(n_fft // 2, int(hop_size)))
        self._fft_size = n_fft
        self._hop_size = hop
        hann_periodic = WindowFactory.hann_periodic(n_fft)
        self._win = np.sqrt(np.maximum(DspConstants.ZERO, hann_periodic)).astype(np.float32)
        self._in_hist = np.zeros(n_fft, dtype=np.float32)
        self._frame_buf = np.zeros(n_fft, dtype=np.float32)
        self._ola_acc = np.zeros(n_fft, dtype=np.float32)

        # Compute exact periodic COLA sum across hops
        win_sq = hann_periodic.astype(np.float64)
        overlap_sum = np.zeros(hop, dtype=np.float64)
        for offset in range(0, n_fft, hop):
            overlap_sum += win_sq[offset : offset + hop]
        mean_cola = float(np.mean(overlap_sum))
        self._cola_inv_scale = (
            DspConstants.UNITY / mean_cola
            if mean_cola > DspPrimitiveConstants.EPSILON
            else DspPrimitiveConstants.COLA_DEFAULT_SCALE
        )
        return True

    def get_fft_size(self) -> int:
        """Return STFT frame size in samples."""
        return self._fft_size

    def get_hop_size(self) -> int:
        """Return hop increment in samples."""
        return self._hop_size

    def reset(self) -> bool:
        """Clear analysis history and OLA accumulator."""
        self._in_hist.fill(DspConstants.ZERO)
        self._frame_buf.fill(DspConstants.ZERO)
        self._ola_acc.fill(DspConstants.ZERO)
        return True

    def analyze_block(self, hop_in: np.ndarray) -> np.ndarray:
        """Slide hop_in into history window and compute complex rfft spectrum."""
        h = self._hop_size
        n_fft = self._fft_size
        keep = n_fft - h
        self._in_hist[:keep] = self._in_hist[h:]
        self._in_hist[keep:] = hop_in[:h]
        np.multiply(self._in_hist, self._win, out=self._frame_buf)
        return FftEngine.rfft(self._frame_buf)

    def synthesize_block(self, spectrum: np.ndarray, hop_out: np.ndarray) -> int:
        """Inverse-FFT spectrum, window, overlap-add, and emit hop_size samples into hop_out."""
        h = self._hop_size
        n_fft = self._fft_size
        keep = n_fft - h
        frame_time = FftEngine.irfft(spectrum, n=n_fft).astype(np.float32)
        np.multiply(frame_time, self._win, out=self._frame_buf)
        self._ola_acc += self._frame_buf
        np.multiply(self._ola_acc[:h], np.float32(self._cola_inv_scale), out=hop_out[:h])
        self._ola_acc[:keep] = self._ola_acc[h:]
        self._ola_acc[keep:] = DspConstants.ZERO
        return h
