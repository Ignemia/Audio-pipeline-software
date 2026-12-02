"""Streaming SOS biquad cascade with persistent state."""


import numpy as np
from scipy import signal

from src.dsp_math.constants import DspConstants


class BiquadSosCascade:
    """Float64 Direct Form II Transposed second-order section IIR cascade."""

    def __init__(self) -> None:
        self._sos: np.ndarray = np.empty((0, 6), dtype=np.float64)
        self._zi: np.ndarray = np.empty((0, 2), dtype=np.float64)
        self._sections: int = 0

    def set_sos(self, sos: np.ndarray) -> bool:
        """Update SOS coefficient matrix cleanly while preserving/sizing float64 state."""
        arr = np.asarray(sos, dtype=np.float64)
        if arr.ndim != 2 or arr.shape[1] != 6:
            return False
        sec = int(arr.shape[0])
        self._sos = arr.copy()
        if sec != self._sections:
            self._zi = np.zeros((sec, 2), dtype=np.float64)
            self._sections = sec
        return True

    def reset(self) -> bool:
        """Zero out DF2T section state registers."""
        if self._sections > 0:
            self._zi.fill(DspConstants.ZERO)
        return True

    def process_into(self, src: np.ndarray, dst: np.ndarray) -> int:
        """Run float64 sosfilt over src[:n] and store float32 output in dst[:n]."""
        n = int(src.shape[0])
        if n <= 0:
            return 0
        if self._sections <= 0:
            np.copyto(dst[:n], src[:n], casting="unsafe")
            return n
        out_f64, zf = signal.sosfilt(self._sos, np.asarray(src[:n], dtype=np.float64), zi=self._zi)
        self._zi[:, :] = zf
        np.copyto(dst[:n], out_f64, casting="unsafe")
        return n
