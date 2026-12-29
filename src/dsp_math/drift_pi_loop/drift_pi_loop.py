"""Type-II PI control law that both clock-drift controllers share."""

from src.dsp_math.clock_drift_constants import ClockDriftConstants
from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_unit_converter import DspUnitConverter


class DriftPiLoop:
    """Turns a buffer fill error into a resampling ratio; the integrator learns the drift.

    The loop runs with a wide bandwidth for the first fast_start_s seconds, then with a narrow one.
    """

    def __init__(self, sample_rate: int, fast_start_s: float) -> None:
        """Start without a drift estimate."""
        try:
            self.__m_rate: float = DspConstants.UNITY
            self.__m_fast_start_s: float = fast_start_s
            self.__m_integral: float = DspConstants.ZERO
            if not self.m_configure(sample_rate):
                raise ValueError(f"Invalid sample rate {sample_rate}")
        except Exception as exc:
            raise RuntimeError("Failed to initialize DriftPiLoop") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Set the rate the fill error is counted in and forget the drift."""
        try:
            self.__m_rate = float(max(1, sample_rate))
            return self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_update(self, error_samples: float, block_s: float, elapsed_s: float) -> float:
        """Advance the loop by one block of block_s seconds and return the ratio (1 + delta).

        error_samples is the measured fill minus its target, elapsed_s the time since the start.
        """
        try:
            bandwidth_hz = (
                ClockDriftConstants.PI_INIT_BANDWIDTH_HZ
                if elapsed_s < self.__m_fast_start_s
                else ClockDriftConstants.PI_STEADY_BANDWIDTH_HZ
            )
            natural_rad_s = DspConstants.TWO_PI * bandwidth_hz
            proportional_gain = (DspConstants.SQRT_TWO * natural_rad_s) / self.__m_rate
            integral_gain = (natural_rad_s * natural_rad_s) / self.__m_rate
            limit = ClockDriftConstants.MAX_DRIFT_RATIO
            self.__m_integral = DspUnitConverter.s_Clamp(
                self.__m_integral + integral_gain * block_s * error_samples, -limit, limit
            )
            delta = DspUnitConverter.s_Clamp(
                proportional_gain * error_samples + self.__m_integral, -limit, limit
            )
            return DspConstants.UNITY + delta
        except Exception as exc:
            raise RuntimeError("DriftPiLoop.m_update failed") from exc
        finally:
            pass

    def m_get_hold_ratio(self) -> float:
        """Return the ratio of the learned drift alone, without advancing the loop."""
        try:
            return DspConstants.UNITY + self.__m_integral
        except Exception:
            return DspConstants.UNITY
        finally:
            pass

    def m_get_drift_ppm(self) -> float:
        """Return the learned drift in parts per million."""
        try:
            return self.__m_integral * ClockDriftConstants.PPM_SCALE
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget the learned drift."""
        try:
            self.__m_integral = DspConstants.ZERO
            return True
        except Exception:
            return False
        finally:
            pass
