"""Only module that calls an FFT library."""

import numpy as np


class FftEngine:
    """Real FFT / inverse real FFT wrapper."""

    @staticmethod
    def s_Rfft(
        samples: np.ndarray,
        n: int | None = None,
        axis: int = -1,
        out: np.ndarray | None = None,
    ) -> np.ndarray:
        """Forward real FFT, zero-padded or truncated to n.

        On the audio thread pass out, which is filled and returned; the values are the same.
        """
        try:
            if samples is None:
                return np.empty(0, dtype=np.complex128)
            return np.fft.rfft(samples, n=n, axis=axis, out=out)
        except Exception as exc:
            raise RuntimeError("FftEngine.s_Rfft failed") from exc
        finally:
            pass

    @staticmethod
    def s_Irfft(
        spectrum: np.ndarray,
        n: int | None = None,
        axis: int = -1,
        out: np.ndarray | None = None,
    ) -> np.ndarray:
        """Inverse real FFT producing n real samples; out as in s_Rfft."""
        try:
            if spectrum is None:
                return np.empty(0, dtype=np.float64)
            return np.fft.irfft(spectrum, n=n, axis=axis, out=out)
        except Exception as exc:
            raise RuntimeError("FftEngine.s_Irfft failed") from exc
        finally:
            pass

    @staticmethod
    def s_PowerInto(spectrum: np.ndarray, work: np.ndarray, out: np.ndarray) -> bool:
        """Write the power of every bin into out, without a new array.

        work is another complex array shaped like spectrum. The values are those of s_Power.
        """
        try:
            np.conjugate(spectrum, out=work, casting="same_kind")
            np.multiply(spectrum, work, out=work, casting="same_kind")
            np.copyto(out, work.real, casting="same_kind")
            return True
        except Exception as exc:
            raise RuntimeError("FftEngine.s_PowerInto failed") from exc
        finally:
            pass

    @staticmethod
    def s_Power(spectrum: np.ndarray) -> np.ndarray:
        """Return the power of every bin of a spectrum as a new float32 array."""
        try:
            return np.real(spectrum * np.conj(spectrum)).astype(np.float32, copy=False)
        except Exception as exc:
            raise RuntimeError("FftEngine.s_Power failed") from exc
        finally:
            pass
