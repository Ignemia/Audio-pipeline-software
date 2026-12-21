"""Band-pass whose edges glide to new positions without clicks."""

import math

import numpy as np

from src.dsp_math.biquad_sos_cascade import BiquadSosCascade
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants
from src.dsp_math.high_pass_sos_designer import HighPassSosDesigner
from src.dsp_math.low_pass_sos_designer import LowPassSosDesigner
from src.dsp_math.parameter_smoother import ParameterSmoother


class SmoothedBandPassFilter:
    """Order-4 high-pass at the lower edge plus order-4 low-pass at the upper edge.

    Same technique as SmoothedHighPassCascade: the edges move on a log-frequency scale and the
    coefficients are rebuilt every sub-block while they move; a resting filter is one call.
    """

    SECTIONS: int = 4
    ORDER: int = 4
    SUB_BLOCK: int = 32
    MIN_EDGE_RATIO: float = 1.05  # the upper edge stays at least 5 % above the lower one
    IGNORED_CHANGE: float = 0.02  # smaller moves are not worth a new design

    def __init__(
        self, sample_rate: int, smooth_ms: float, low_hz: float, high_hz: float
    ) -> None:
        """Build the filter resting at low_hz..high_hz."""
        try:
            self.__m_sample_rate: int = sample_rate
            self.__m_sos: np.ndarray = np.zeros(
                (self.SECTIONS, HighPassSosDesigner.SOS_COLUMNS), dtype=np.float64
            )
            self.__m_cascade: BiquadSosCascade = BiquadSosCascade()
            self.__m_low: ParameterSmoother = ParameterSmoother(
                math.log2(low_hz), sample_rate, smooth_ms
            )
            self.__m_high: ParameterSmoother = ParameterSmoother(
                math.log2(high_hz), sample_rate, smooth_ms
            )
            if not self.m_set_band(low_hz, high_hz, True) or not self.__m_rebuild():
                raise ValueError(f"invalid band {low_hz}..{high_hz} Hz")
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize SmoothedBandPassFilter: {exc}") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int, smooth_ms: float) -> bool:
        """Change rate or glide time; edges jump to their targets and the state is cleared."""
        try:
            self.__m_sample_rate = sample_rate
            self.__m_low.m_configure(sample_rate, smooth_ms)
            self.__m_high.m_configure(sample_rate, smooth_ms)
            return self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_set_band(self, low_hz: float, high_hz: float, immediate: bool) -> bool:
        """Set new edges; moves under 2 % are ignored unless immediate."""
        try:
            if low_hz <= 0.0 or high_hz < low_hz * self.MIN_EDGE_RATIO:
                return False
            target_low, target_high = math.log2(low_hz), math.log2(high_hz)
            ignored = math.log2(1.0 + self.IGNORED_CHANGE)
            moved = max(
                abs(target_low - self.__m_low.m_get_target()),
                abs(target_high - self.__m_high.m_get_target()),
            )
            if moved < ignored and not immediate:
                return True
            self.__m_low.m_set_target(target_low, immediate)
            self.__m_high.m_set_target(target_high, immediate)
            return self.__m_rebuild() if immediate else True
        except Exception:
            return False
        finally:
            pass

    def m_get_edges_hz(self) -> tuple[float, float]:
        """Return the edges the filter uses right now."""
        try:
            return (2.0 ** self.__m_low.m_get_current(), 2.0 ** self.__m_high.m_get_current())
        except Exception:
            return (0.0, 0.0)
        finally:
            pass

    def __m_is_ramping(self) -> bool:
        """Return True while an edge has not reached its target."""
        try:
            eps = DspPrimitiveConstants.SNAP_EPSILON
            return any(
                abs(edge.m_get_current() - edge.m_get_target()) > eps
                for edge in (self.__m_low, self.__m_high)
            )
        except Exception:
            return False
        finally:
            pass

    def __m_rebuild(self) -> bool:
        """Design all sections for the current edges and load them, keeping the state."""
        try:
            low_hz, high_hz = self.m_get_edges_hz()
            return (
                HighPassSosDesigner.s_BuildSosMatrixInto(
                    low_hz,
                    self.ORDER,
                    HighPassSosDesigner.BUTTERWORTH_Q,
                    self.__m_sample_rate,
                    self.__m_sos[:2],
                )
                and LowPassSosDesigner.s_BuildSosMatrixInto(
                    high_hz, self.__m_sample_rate, self.__m_sos[2:]
                )
                and self.__m_cascade.m_set_sos(self.__m_sos)
            )
        except Exception:
            return False
        finally:
            pass

    def m_process_into(self, src: np.ndarray, dst: np.ndarray, count: int) -> int:
        """Filter src[:count] into dst[:count]; returns count."""
        try:
            if count <= 0:
                return 0
            if not self.__m_is_ramping():
                return self.__m_cascade.m_process_into(src[:count], dst[:count])
            for start in range(0, count, self.SUB_BLOCK):
                length = min(self.SUB_BLOCK, count - start)
                self.__m_low.m_advance(length)
                self.__m_high.m_advance(length)
                if not self.__m_rebuild():
                    raise RuntimeError("Band-pass design failed")
                part = slice(start, start + length)
                self.__m_cascade.m_process_into(src[part], dst[part])
            return count
        except Exception as exc:
            raise RuntimeError("SmoothedBandPassFilter.m_process_into failed") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear the filter memory and jump to the target edges."""
        try:
            self.__m_low.m_set_target(self.__m_low.m_get_target(), True)
            self.__m_high.m_set_target(self.__m_high.m_get_target(), True)
            self.__m_cascade.m_reset()
            return self.__m_rebuild()
        except Exception:
            return False
        finally:
            pass
