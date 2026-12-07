"""High-pass SOS cascade with log-cutoff / Q smoothing and a sub-block coefficient ramp."""

import math

import numpy as np

from src.dsp_math.biquad_sos_cascade import BiquadSosCascade
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants
from src.dsp_math.high_pass_sos_designer import HighPassSosDesigner
from src.dsp_math.parameter_smoother import ParameterSmoother


class SmoothedHighPassCascade:
    """One float64 DF2T high-pass cascade whose coefficients follow smoothed targets.

    While a smoothed parameter is still moving, coefficients are rebuilt every sub_block
    samples (audit 2026-12-07: per-block updates do not remove clicks, <=32 samples does).
    When static, the whole block runs through one sosfilt call.
    """

    DEFAULT_SUB_BLOCK: int = 32

    def __init__(
        self,
        sample_rate: int,
        smooth_ms: float,
        sub_block: int,
        cutoff_hz: float,
        order: int,
        q_eff: float,
    ) -> None:
        """Build the cascade at cutoff_hz / order / q_eff with smoothers already at target."""
        try:
            self.__m_sample_rate: int = sample_rate
            self.__m_sub_block: int = max(1, sub_block)
            self.__m_order: int = order
            self.__m_dirty: bool = True
            self.__m_sos: np.ndarray = np.zeros(
                (HighPassSosDesigner.FIXED_SOS_SECTIONS, HighPassSosDesigner.SOS_COLUMNS),
                dtype=np.float64,
            )
            self.__m_cascade: BiquadSosCascade = BiquadSosCascade()
            self.__m_fc: ParameterSmoother = ParameterSmoother(
                math.log2(float(cutoff_hz)), self.__m_sample_rate, smooth_ms
            )
            self.__m_q: ParameterSmoother = ParameterSmoother(
                float(q_eff), self.__m_sample_rate, smooth_ms
            )
            if not self.__m_rebuild():
                raise RuntimeError("Initial high-pass design failed")
        except Exception as exc:
            raise RuntimeError("Failed to initialize SmoothedHighPassCascade") from exc
        finally:
            pass

    def __m_rebuild(self) -> bool:
        """Design the SOS from the current smoothed values and load it in place."""
        try:
            ok = HighPassSosDesigner.s_BuildSosMatrixInto(
                2.0 ** self.__m_fc.m_get_current(),
                self.__m_order,
                self.__m_q.m_get_current(),
                self.__m_sample_rate,
                self.__m_sos,
            )
            if not ok:
                return False
            self.__m_dirty = False
            return self.__m_cascade.m_set_sos(self.__m_sos)
        except Exception:
            return False
        finally:
            pass

    def m_configure(self, sample_rate: int, smooth_ms: float) -> bool:
        """Re-target the sample rate, snap smoothers to target and clear filter state."""
        try:
            self.__m_sample_rate = sample_rate
            self.__m_fc.m_configure(self.__m_sample_rate, smooth_ms)
            self.__m_q.m_configure(self.__m_sample_rate, smooth_ms)
            return self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_set_order(self, order: int) -> bool:
        """Select filter order 1..4 (coefficients rebuild on the next block)."""
        try:
            if order < HighPassSosDesigner.MIN_ORDER or order > HighPassSosDesigner.MAX_ORDER:
                return False
            self.__m_order = order
            self.__m_dirty = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_order(self) -> int:
        """Return the active filter order."""
        try:
            return self.__m_order
        except Exception:
            return 0
        finally:
            pass

    def m_set_targets(self, cutoff_hz: float, q_eff: float, immediate: bool) -> bool:
        """Set cutoff / Q targets; immediate=True snaps without a ramp."""
        try:
            if cutoff_hz <= 0.0 or q_eff <= 0.0:
                return False
            self.__m_fc.m_set_target(math.log2(float(cutoff_hz)), immediate)
            self.__m_q.m_set_target(float(q_eff), immediate)
            self.__m_dirty = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_copy_smoothed_state_from(self, other: "SmoothedHighPassCascade") -> bool:
        """Start from other's current smoothed cutoff and Q (filter state is not copied)."""
        try:
            self.__m_fc.m_set_target(math.log2(other.m_get_smoothed_cutoff_hz()), True)
            self.__m_q.m_set_target(other.m_get_smoothed_q(), True)
            self.__m_dirty = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_ramping(self) -> bool:
        """Return True while cutoff or Q has not reached its target."""
        try:
            eps = DspPrimitiveConstants.SNAP_EPSILON
            fc_moving = abs(self.__m_fc.m_get_current() - self.__m_fc.m_get_target()) > eps
            q_moving = abs(self.__m_q.m_get_current() - self.__m_q.m_get_target()) > eps
            return fc_moving or q_moving
        except Exception:
            return False
        finally:
            pass

    def m_get_smoothed_cutoff_hz(self) -> float:
        """Return the current smoothed cutoff in Hz."""
        try:
            return float(2.0 ** self.__m_fc.m_get_current())
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_smoothed_q(self) -> float:
        """Return the current smoothed effective Q."""
        try:
            return self.__m_q.m_get_current()
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_sos_view(self) -> np.ndarray:
        """Return the live (2, 6) SOS buffer (read-only use)."""
        try:
            return self.__m_sos
        except Exception as exc:
            raise RuntimeError("SmoothedHighPassCascade SOS unavailable") from exc
        finally:
            pass

    def m_process_into(self, src: np.ndarray, dst: np.ndarray, count: int) -> int:
        """Filter src[:count] into dst[:count], ramping coefficients while targets move."""
        try:
            if count <= 0:
                return 0
            if not self.m_is_ramping():
                if self.__m_dirty and not self.__m_rebuild():
                    raise RuntimeError("High-pass design failed")
                return self.__m_cascade.m_process_into(src[:count], dst[:count])
            step = self.__m_sub_block
            for off in range(0, count, step):
                m = min(step, count - off)
                self.__m_fc.m_advance(m)
                self.__m_q.m_advance(m)
                if not self.__m_rebuild():
                    raise RuntimeError("High-pass design failed")
                self.__m_cascade.m_process_into(src[off : off + m], dst[off : off + m])
            return count
        except Exception as exc:
            raise RuntimeError("SmoothedHighPassCascade.m_process_into failed") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Zero filter state and snap smoothers to their targets."""
        try:
            self.__m_fc.m_set_target(self.__m_fc.m_get_target(), True)
            self.__m_q.m_set_target(self.__m_q.m_get_target(), True)
            self.__m_dirty = True
            self.__m_cascade.m_reset()
            return self.__m_rebuild()
        except Exception:
            return False
        finally:
            pass
