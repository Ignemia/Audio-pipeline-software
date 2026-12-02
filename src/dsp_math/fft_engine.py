"""Only module that calls an FFT library."""

import numpy as np


class FftEngine:
    """Real FFT / inverse real FFT with the same numerical behaviour as the legacy direct calls."""

    @classmethod
    def rfft(cls, samples: np.ndarray, n: int | None = None, axis: int = -1) -> np.ndarray:
        """Forward real FFT, zero-padded or truncated to n."""
        return np.fft.rfft(samples, n=n, axis=axis)

    @classmethod
    def irfft(cls, spectrum: np.ndarray, n: int | None = None, axis: int = -1) -> np.ndarray:
        """Inverse real FFT producing n real samples."""
        return np.fft.irfft(spectrum, n=n, axis=axis)
