"""A glide that starts without a kink, for gains that jump by many dB under a loud sound."""

import numpy as np
from scipy import signal

from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants
from src.dsp_math.dsp_unit_converter import DspUnitConverter
from src.dsp_math.i_value_glide import IValueGlide
from src.dsp_math.scratch_buffer import ScratchBuffer


class SoftStartGlide(IValueGlide):
    """Four equal one-pole smoothers in a row.

    One smoother (ParameterSmoother) leaves the old value at full speed, and that kink clicks
    when the step is large. The row speeds up gently and needs the same time to get there. A new
    target in the middle of a glide bends the curve, so it does not click either.
    """

    def __init__(self, initial_value: float, sample_rate: int, smooth_ms: float) -> None:
        """Rest at initial_value; after smooth_ms a step has arrived by 63 %, like one smoother."""
        try:
            self.__m_target: float = float(initial_value)
            self.__m_coefficient: float = DspConstants.ZERO
            stages = DspPrimitiveConstants.GLIDE_STAGES
            # one row (b0, b1, b2, a0, a1, a2) and one state (z0, z1) per smoother
            self.__m_sections: np.ndarray = np.zeros((stages, 6), dtype=np.float64)
            self.__m_state: np.ndarray = np.zeros((stages, 2), dtype=np.float64)
            self.__m_target_scratch: np.ndarray = np.zeros(
                DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY, dtype=np.float64
            )
            if not self.m_configure(sample_rate, smooth_ms):
                raise ValueError(f"Invalid rate {sample_rate} or smoothing time {smooth_ms} ms")
        except Exception as exc:
            raise RuntimeError("Failed to initialize SoftStartGlide") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int, smooth_ms: float) -> bool:
        """Take over a sample rate and a smoothing time; 0 ms jumps, else a glide goes on."""
        try:
            if sample_rate <= 0 or smooth_ms < DspConstants.ZERO:
                return False
            previous = self.__m_coefficient
            stage_ms = smooth_ms / DspPrimitiveConstants.GLIDE_STAGE_TIMES
            self.__m_coefficient = DspUnitConverter.s_TimeMsToCoeff(stage_ms, sample_rate)
            self.__m_sections[:, 0] = DspConstants.UNITY - self.__m_coefficient
            self.__m_sections[:, 3] = DspConstants.UNITY
            self.__m_sections[:, 4] = -self.__m_coefficient
            if previous <= DspConstants.ZERO:
                return self.m_snap_to(self.__m_target)
            # A state is coefficient * value: this keeps the value of every smoother.
            self.__m_state *= self.__m_coefficient / previous
            return True
        except Exception:
            return False
        finally:
            pass

    def m_set_target(self, target: float) -> bool:
        """Set the value to glide to."""
        try:
            self.__m_target = float(target)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_snap_to(self, value: float) -> bool:
        """Jump to value at once and rest there."""
        try:
            self.__m_target = float(value)
            self.__m_state[:, 0] = self.__m_coefficient * self.__m_target
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_settled(self) -> bool:
        """Return True once every smoother has arrived at the target."""
        try:
            at_rest = self.__m_coefficient * self.__m_target
            distance = max(abs(float(state) - at_rest) for state in self.__m_state[:, 0])
            return distance <= DspPrimitiveConstants.SNAP_EPSILON
        except Exception:
            return True
        finally:
            pass

    def m_fill_ramp(self, dst: np.ndarray, count: int) -> bool:
        """Write the next count values into dst; raises when it cannot write all of them."""
        try:
            if count <= 0:
                return True
            if dst.shape[0] < count:
                raise ValueError("ramp buffer shorter than the block")
            if self.m_is_settled():
                dst[:count] = self.__m_target
                return self.m_snap_to(self.__m_target)
            self.__m_target_scratch = ScratchBuffer.s_Ensure(self.__m_target_scratch, count)
            targets = self.__m_target_scratch[:count]
            targets.fill(self.__m_target)
            ramp, state = signal.sosfilt(self.__m_sections, targets, zi=self.__m_state)
            np.copyto(self.__m_state, state)
            np.copyto(dst[:count], ramp, casting="unsafe")
            return True
        except Exception as exc:
            raise RuntimeError("SoftStartGlide.m_fill_ramp failed") from exc
        finally:
            pass
