"""Sawtooth-free FIFO fill seen by a block consumer (Adriaensen 2012, research section 3.4)."""

from src.dsp_math.clock_drift_constants import ClockDriftConstants
from src.dsp_math.dsp_constants import DspConstants


class ConsumerPhaseFillEstimator:
    """Removes the consumer's block-read sawtooth from a FIFO fill sampled at producer time.

    A device callback drains N frames at once every N/fs seconds, so the raw fill seen by the
    producer jumps by N at each read. When producer and consumer periods are commensurate the
    producer always samples the same phase of that sawtooth and the error aliases into a slow
    beat. Treating the read as continuous consumption over the following period,
    est = fill + (0.5 - phase) * N with phase = (now - t_read) / (N / fs), gives a fill whose
    mean over one period equals the raw mean (so the target calibration is unchanged) and which
    no longer depends on when in the period the producer looks.
    """

    MAX_PHASE: float = ClockDriftConstants.DLL_MAX_PROGRESS
    MID_PHASE: float = DspConstants.HALF  # the middle of the period, not a tuning value

    def __init__(self, sample_rate: int = 0) -> None:
        """Bind the consumer sample rate (0 = estimate disabled, raw fill returned)."""
        try:
            self.__m_rate: float = DspConstants.ZERO
            if not self.m_configure(sample_rate):
                raise ValueError(f"Invalid sample rate {sample_rate}")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing ConsumerPhaseFillEstimator: {exc}") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Set the consumer sample rate."""
        try:
            self.__m_rate = float(max(0, sample_rate))
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_phase(self, now_s: float, last_read_s: float, last_read_frames: int) -> float:
        """Return the elapsed fraction of the consumer period, clamped to [0, MAX_PHASE]."""
        try:
            if last_read_frames <= 0 or self.__m_rate <= DspConstants.ZERO:
                return self.MID_PHASE
            period_s = float(last_read_frames) / self.__m_rate
            phase = (now_s - last_read_s) / period_s
            return max(DspConstants.ZERO, min(self.MAX_PHASE, phase))
        except Exception:
            return self.MID_PHASE
        finally:
            pass

    def m_estimate(
        self, fill: int, now_s: float, last_read_s: float, last_read_frames: int
    ) -> float:
        """Return the sawtooth-free fill; the raw fill before the first read is known."""
        try:
            phase = self.m_get_phase(now_s, last_read_s, last_read_frames)
            return float(fill) + (self.MID_PHASE - phase) * float(max(0, last_read_frames))
        except Exception:
            return float(fill)
        finally:
            pass
