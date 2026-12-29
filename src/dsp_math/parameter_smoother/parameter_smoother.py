"""Zipper-free exponential parameter smoother."""

import numpy as np
from scipy import signal

from src.dsp_core import DspBaseConstants
from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants
from src.dsp_math.dsp_unit_converter import DspUnitConverter
from src.dsp_math.i_value_glide import IValueGlide
from src.dsp_math.scratch_buffer import ScratchBuffer


class ParameterSmoother(IValueGlide):
    """Zipper-free per-sample exponential smoother using vectorized C-level lfilter."""

    def __init__(
        self,
        initial_value: float = DspConstants.UNITY,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        smooth_ms: float = DspPrimitiveConstants.DEFAULT_SMOOTH_MS,
    ) -> None:
        """Initialize parameter smoother coefficients and scratch array."""
        try:
            self.__m_sample_rate: int = sample_rate
            self.__m_smooth_ms: float = float(smooth_ms)
            self.__m_current: float = float(initial_value)
            self.__m_target: float = float(initial_value)
            self.__m_alpha: float = DspConstants.ZERO
            self.__m_numerator: np.ndarray = np.array([DspConstants.UNITY], dtype=np.float64)
            self.__m_denominator: np.ndarray = np.array(
                [DspConstants.UNITY, DspConstants.ZERO], dtype=np.float64
            )
            self.__m_filter_state: np.ndarray = np.zeros(1, dtype=np.float64)
            self.__m_step_scratch: np.ndarray = np.zeros(
                DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY,
                dtype=np.float64,
            )
            if not self.m_configure(sample_rate=sample_rate, smooth_ms=smooth_ms):
                raise ValueError(f"Invalid rate {sample_rate} or smoothing time {smooth_ms} ms")
        except Exception as exc:
            raise RuntimeError("Failed to initialize ParameterSmoother") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int, smooth_ms: float) -> bool:
        """Update sample rate and smoothing time constant."""
        try:
            clamped_ms = max(
                DspPrimitiveConstants.MIN_SMOOTH_MS,
                min(DspPrimitiveConstants.MAX_SMOOTH_MS, float(smooth_ms)),
            )
            self.__m_sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            self.__m_smooth_ms = clamped_ms
            self.__m_alpha = DspUnitConverter.s_TimeMsToCoeff(clamped_ms, self.__m_sample_rate)
            one_minus_alpha = DspConstants.UNITY - self.__m_alpha
            self.__m_numerator[0] = one_minus_alpha
            self.__m_denominator[0] = DspConstants.UNITY
            self.__m_denominator[1] = -self.__m_alpha
            return True
        except Exception:
            return False
        finally:
            pass

    def m_set_target(self, target: float) -> bool:
        """Set the value to ramp to; without a smoothing time it is taken at once."""
        try:
            self.__m_target = float(target)
            if self.__m_smooth_ms <= DspConstants.ZERO:
                self.__m_current = self.__m_target
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_current(self) -> float:
        """Return most recent smoothed output sample value."""
        try:
            return self.__m_current
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_get_target(self) -> float:
        """Return target scalar value."""
        try:
            return self.__m_target
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_is_settled(self) -> bool:
        """Return True once the current value has arrived at the target."""
        try:
            return abs(self.__m_current - self.__m_target) <= DspPrimitiveConstants.SNAP_EPSILON
        except Exception:
            return True
        finally:
            pass

    def m_get_smooth_ms(self) -> float:
        """Return configured smoothing time constant in milliseconds."""
        try:
            return self.__m_smooth_ms
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_snap_to(self, value: float) -> bool:
        """Jump to value at once: it is both the current and the target value."""
        try:
            self.__m_current = float(value)
            self.__m_target = float(value)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_advance(self, count: int) -> float:
        """Advance the smoother by count samples in closed form and return the new current value."""
        try:
            if count <= 0:
                return self.__m_current
            if self.__m_smooth_ms <= DspConstants.ZERO or self.m_is_settled():
                self.__m_current = self.__m_target
            else:
                decay = self.__m_alpha ** count
                self.__m_current = self.__m_target + (self.__m_current - self.__m_target) * decay
                if self.m_is_settled():
                    self.__m_current = self.__m_target
            return self.__m_current
        except Exception:
            return self.__m_current
        finally:
            pass

    def m_fill_ramp(self, dst: np.ndarray, count: int) -> bool:
        """Populate dst[:count] with smoothed per-sample gain/ceiling trajectory.

        Raises when it cannot fill all of them, so no caller applies the last block's ramp.
        """
        try:
            if count <= 0:
                return True
            if dst.shape[0] < count:
                raise ValueError("ramp buffer shorter than the block")
            if self.__m_smooth_ms <= DspConstants.ZERO or self.m_is_settled():
                self.__m_current = self.__m_target
                dst[:count] = np.float32(self.__m_target)
                return True
            self.__m_step_scratch = ScratchBuffer.s_Ensure(self.__m_step_scratch, count)
            step_in = self.__m_step_scratch[:count]
            step_in.fill(self.__m_target)
            self.__m_filter_state[0] = self.__m_alpha * self.__m_current
            ramp, _ = signal.lfilter(
                self.__m_numerator, self.__m_denominator, step_in, zi=self.__m_filter_state
            )
            self.__m_current = float(ramp[count - 1])
            np.copyto(dst[:count], ramp, casting="unsafe")
            return True
        except Exception as exc:
            raise RuntimeError("ParameterSmoother.m_fill_ramp failed") from exc
        finally:
            pass
