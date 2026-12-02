"""Zipper-free exponential parameter smoother."""


import numpy as np
from scipy import signal

from src.dsp_core import DspBaseConstants
from src.dsp_math.constants import DspConstants
from src.dsp_math.primitive_constants import DspPrimitiveConstants
from src.dsp_math.unit_converter import DspUnitConverter


class ParameterSmoother:
    """Zipper-free per-sample exponential smoother using vectorized C-level lfilter."""

    def __init__(
        self,
        initial_value: float = DspConstants.UNITY,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        smooth_ms: float = DspPrimitiveConstants.DEFAULT_SMOOTH_MS,
    ) -> None:
        self._sample_rate: int = sample_rate
        self._smooth_ms: float = float(smooth_ms)
        self._current: float = float(initial_value)
        self._target: float = float(initial_value)
        self._alpha: float = DspConstants.ZERO
        self._b: np.ndarray = np.array([DspConstants.UNITY], dtype=np.float64)
        self._a: np.ndarray = np.array([DspConstants.UNITY, DspConstants.ZERO], dtype=np.float64)
        self._zi: np.ndarray = np.zeros(1, dtype=np.float64)
        self._ones_scratch: np.ndarray = np.ones(
            DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY,
            dtype=np.float64,
        )
        self.configure(sample_rate=sample_rate, smooth_ms=smooth_ms)

    def configure(self, sample_rate: int, smooth_ms: float) -> bool:
        """Update sample rate and smoothing time constant cleanly."""
        clamped_ms = max(
            DspPrimitiveConstants.MIN_SMOOTH_MS,
            min(DspPrimitiveConstants.MAX_SMOOTH_MS, float(smooth_ms)),
        )
        self._sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, int(sample_rate))
        self._smooth_ms = clamped_ms
        self._alpha = DspUnitConverter.time_ms_to_coeff(clamped_ms, self._sample_rate)
        one_minus_alpha = DspConstants.UNITY - self._alpha
        self._b[0] = one_minus_alpha
        self._a[0] = DspConstants.UNITY
        self._a[1] = -self._alpha
        self._zi[0] = self._alpha * self._current
        return True

    def set_target(self, target: float, immediate: bool = False) -> bool:
        """Set target scalar value, optionally snapping current state immediately."""
        self._target = float(target)
        if immediate or self._smooth_ms <= DspConstants.ZERO:
            self._current = self._target
            self._zi[0] = self._alpha * self._current
        return True

    def get_current(self) -> float:
        """Return most recent smoothed output sample value."""
        return self._current

    def get_target(self) -> float:
        """Return target scalar value."""
        return self._target

    def get_smooth_ms(self) -> float:
        """Return configured smoothing time constant in milliseconds."""
        return self._smooth_ms

    def reset(self, value: float = DspConstants.UNITY) -> bool:
        """Reset current and target state immediately to value."""
        self._current = float(value)
        self._target = float(value)
        self._zi[0] = self._alpha * self._current
        return True

    def fill_ramp(self, dst: np.ndarray, count: int) -> bool:
        """Populate dst[:count] with smoothed per-sample gain/ceiling trajectory."""
        if count <= 0:
            return True
        if (
            self._smooth_ms <= DspConstants.ZERO
            or abs(self._current - self._target) <= DspPrimitiveConstants.SNAP_EPSILON
        ):
            self._current = self._target
            self._zi[0] = self._alpha * self._current
            dst[:count] = np.float32(self._target)
            return True

        if self._ones_scratch.shape[0] < count:
            self._ones_scratch = np.ones(count, dtype=np.float64)

        step_in = self._ones_scratch[:count] * self._target
        self._zi[0] = self._alpha * self._current
        ramp, zf = signal.lfilter(self._b, self._a, step_in, zi=self._zi)
        self._zi[0] = float(zf[0])
        self._current = float(ramp[count - 1])
        np.copyto(dst[:count], ramp, casting="unsafe")
        return True
