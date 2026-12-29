"""Second-order PI loop holding a consumer-clocked FIFO at a target fill (producer-side ASRC)."""

from src.dsp_core import DspBaseConstants
from src.dsp_math.clock_drift_constants import ClockDriftConstants
from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_unit_converter import DspUnitConverter


class FillLevelDriftController:
    """Maps a smoothed FIFO fill error to a resampling step ratio (loopback-ASRC PI law).

    The producer (DSP worker, mic clock) resamples by the returned ratio before writing into a ring
    that a device callback drains on its own clock. A ratio above 1 consumes more source samples per
    output sample, so a too-full ring drains back toward the target.
    """

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        target_fill_samples: float = float(DspBaseConstants.DEFAULT_BUFFER_SIZE),
    ) -> None:
        """Initialize loop state for sample_rate and target_fill_samples."""
        try:
            self.__m_rate: float = DspConstants.UNITY
            self.__m_target: float = DspConstants.UNITY
            self.__m_fill_ema: float = DspConstants.UNITY
            self.__m_z_int: float = DspConstants.ZERO
            self.__m_elapsed_s: float = DspConstants.ZERO
            if not self.m_configure(sample_rate, target_fill_samples):
                raise ValueError(f"Invalid rate {sample_rate} or target {target_fill_samples}")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing FillLevelDriftController: {exc}") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int, target_fill_samples: float) -> bool:
        """Re-target the loop and reset its state."""
        try:
            self.__m_rate = float(max(1, sample_rate))
            self.__m_target = max(DspConstants.UNITY, float(target_fill_samples))
            return self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_update(self, fill_samples: float, block_frames: int) -> float:
        """Return the step ratio for the next producer block given the current ring fill."""
        try:
            block_s = float(max(1, block_frames)) / self.__m_rate
            alpha = DspConstants.UNITY - DspUnitConverter.s_StepToCoeff(
                block_s, ClockDriftConstants.FILL_SMOOTH_S
            )
            self.__m_fill_ema += alpha * (float(fill_samples) - self.__m_fill_ema)
            self.__m_elapsed_s += block_s
            bandwidth_hz = (
                ClockDriftConstants.PI_INIT_BANDWIDTH_HZ
                if self.__m_elapsed_s < ClockDriftConstants.FILL_INIT_DURATION_S
                else ClockDriftConstants.PI_STEADY_BANDWIDTH_HZ
            )
            natural_rad_s = DspConstants.TWO_PI * bandwidth_hz
            proportional_gain = (DspConstants.SQRT_TWO * natural_rad_s) / self.__m_rate
            integral_gain = (natural_rad_s * natural_rad_s) / self.__m_rate
            err = self.__m_fill_ema - self.__m_target
            max_d = ClockDriftConstants.MAX_DRIFT_RATIO
            self.__m_z_int = max(-max_d, min(max_d, self.__m_z_int + integral_gain * block_s * err))
            delta = max(-max_d, min(max_d, proportional_gain * err + self.__m_z_int))
            return DspConstants.UNITY + delta
        except Exception:
            return DspConstants.UNITY
        finally:
            pass

    def m_get_hold_ratio(self) -> float:
        """Return the drift-only ratio (1 + integrator) without advancing the loop (anti-windup)."""
        try:
            return DspConstants.UNITY + self.__m_z_int
        except Exception:
            return DspConstants.UNITY
        finally:
            pass

    def m_reseed_fill(self) -> bool:
        """Re-seed the smoothed fill at the target after a resync, keeping the drift estimate."""
        try:
            self.__m_fill_ema = self.__m_target
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_drift_ppm(self) -> float:
        """Return the integrator's steady-state clock offset estimate in ppm."""
        try:
            return self.__m_z_int * ClockDriftConstants.PPM_SCALE
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_get_fill_ms(self) -> float:
        """Return the smoothed ring fill in milliseconds."""
        try:
            return DspUnitConverter.s_SamplesToMs(self.__m_fill_ema, self.__m_rate)
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_get_target_fill_samples(self) -> float:
        """Return the configured target fill in samples."""
        try:
            return self.__m_target
        except Exception:
            return DspConstants.UNITY
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear the integrator, smoothing state and elapsed time."""
        try:
            self.__m_fill_ema = self.__m_target
            self.__m_z_int = DspConstants.ZERO
            self.__m_elapsed_s = DspConstants.ZERO
            return True
        except Exception:
            return False
        finally:
            pass
