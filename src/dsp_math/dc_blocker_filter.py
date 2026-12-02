"""First-order DC blocker."""

import math

import numpy as np
from scipy import signal

from src.dsp_core import DspBaseConstants
from src.dsp_math.constants import DspConstants
from src.dsp_math.primitive_constants import DspPrimitiveConstants


class DcBlockerFilter:
    """Reusable 1st-order Smith 5 Hz DC blocker maintaining float64 IIR state."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        cutoff_hz: float = DspPrimitiveConstants.DC_BLOCK_DEFAULT_HZ,
    ) -> None:
        self._sample_rate: int = sample_rate
        self._cutoff_hz: float = cutoff_hz
        self._b: np.ndarray = np.zeros(2, dtype=np.float64)
        self._a: np.ndarray = np.ones(2, dtype=np.float64)
        self._zi: np.ndarray = np.zeros(1, dtype=np.float64)
        self._dc_est: float = DspConstants.ZERO
        self.configure(sample_rate=sample_rate, cutoff_hz=cutoff_hz)

    def configure(
        self,
        sample_rate: int,
        cutoff_hz: float = DspPrimitiveConstants.DC_BLOCK_DEFAULT_HZ,
    ) -> bool:
        """Compute float64 Smith DC-blocker coefficients for sample_rate and cutoff_hz."""
        sr = max(DspBaseConstants.MIN_SAMPLE_RATE, int(sample_rate))
        fc = max(
            DspPrimitiveConstants.MIN_DC_HZ,
            min(DspPrimitiveConstants.MAX_DC_HZ, float(cutoff_hz)),
        )
        self._sample_rate = sr
        self._cutoff_hz = fc
        radius = math.exp(-DspConstants.TWO_PI * fc / float(sr))
        k_gain = DspConstants.HALF * (DspConstants.UNITY + radius)
        self._b[0] = k_gain
        self._b[1] = -k_gain
        self._a[0] = DspConstants.UNITY
        self._a[1] = -radius
        self.reset()
        return True

    def get_dc_estimate(self) -> float:
        """Return estimated removed DC offset from the most recent block."""
        return self._dc_est

    def reset(self) -> bool:
        """Zero out IIR delay register."""
        self._zi.fill(DspConstants.ZERO)
        self._dc_est = DspConstants.ZERO
        return True

    def process_into(self, src: np.ndarray, dst: np.ndarray) -> int:
        """Filter src[:n] in float64 precision and store float32 output into dst[:n]."""
        n = int(src.shape[0])
        if n <= 0:
            return 0
        src_f64 = np.asarray(src[:n], dtype=np.float64)
        filtered, zf = signal.lfilter(self._b, self._a, src_f64, zi=self._zi)
        self._zi[0] = float(zf[0])
        self._dc_est = float(np.mean(src_f64 - filtered))
        np.copyto(dst[:n], filtered, casting="unsafe")
        return n
