"""dB/linear conversion, time-constant conversion, and NaN/Inf sanitizing."""

import math

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants


class DspUnitConverter:
    """Pure class-encapsulated dB/linear math, time-constant conversion, and sanitizing."""

    @staticmethod
    def s_DbToLinear(db: float) -> float:
        """Convert decibels to linear amplitude."""
        try:
            return float(DspConstants.DB_BASE ** (float(db) / DspConstants.DB_AMP_FACTOR))
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    @staticmethod
    def s_OctaveBandwidthToQ(octaves: np.ndarray, scale: float) -> np.ndarray:
        """Return scale times the Q of a band that is that many octaves wide."""
        try:
            return scale * 2.0 ** (octaves / 2.0) / (2.0**octaves - 1.0)
        except Exception as exc:
            raise RuntimeError("DspUnitConverter.s_OctaveBandwidthToQ failed") from exc
        finally:
            pass

    @staticmethod
    def s_LinearToDb(
        linear: float,
        floor_db: float = DspPrimitiveConstants.DEFAULT_FLOOR_DB,
    ) -> float:
        """Convert linear amplitude to decibels clamped by floor_db."""
        try:
            mag = max(abs(float(linear)), DspPrimitiveConstants.EPSILON)
            val = DspConstants.DB_AMP_FACTOR * math.log10(mag)
            return float(val if val > floor_db else floor_db)
        except Exception:
            return float(floor_db)
        finally:
            pass

    @staticmethod
    def s_PowerRatioToDb(
        ratio: float,
        min_ratio: float = DspPrimitiveConstants.EPSILON,
    ) -> float:
        """Convert a power ratio to decibels: 10*log10(max(min_ratio, ratio))."""
        try:
            return float(DspConstants.DB_POWER_FACTOR * math.log10(max(min_ratio, float(ratio))))
        except Exception:
            return DspPrimitiveConstants.DEFAULT_FLOOR_DB
        finally:
            pass

    @staticmethod
    def s_AmpToDbInto(
        work: np.ndarray,
        out: np.ndarray,
        epsilon: float,
        floor_db: float,
        ceil_db: float,
    ) -> bool:
        """In place: out = clip(20*log10(max(|work|, epsilon)), floor_db, ceil_db).

        Raises when it cannot convert, so no caller goes on with the last block's values.
        """
        try:
            scalar = work.dtype.type
            np.abs(work, out=work)
            np.maximum(work, scalar(epsilon), out=work)
            np.log10(work, out=work)
            np.multiply(work, scalar(DspConstants.DB_AMP_FACTOR), out=work)
            np.clip(work, scalar(floor_db), scalar(ceil_db), out=out)
            return True
        except Exception as exc:
            raise RuntimeError("DspUnitConverter.s_AmpToDbInto failed") from exc
        finally:
            pass

    @staticmethod
    def s_PowerToDbInto(
        power: np.ndarray,
        epsilon: float,
        floor_db: float,
        ceil_db: float,
    ) -> bool:
        """In place: power = clip(10*log10(max(power, epsilon)), floor_db, ceil_db).

        Raises when it cannot convert.
        """
        try:
            np.maximum(power, epsilon, out=power)
            np.log10(power, out=power)
            np.multiply(power, DspConstants.DB_POWER_FACTOR, out=power)
            np.clip(power, floor_db, ceil_db, out=power)
            return True
        except Exception as exc:
            raise RuntimeError("DspUnitConverter.s_PowerToDbInto failed") from exc
        finally:
            pass

    @staticmethod
    def s_DbToLinearInto(db_buf: np.ndarray, out: np.ndarray) -> bool:
        """Out-of-place zero-alloc conversion: out = 10**(db_buf / 20.0).

        Raises when it cannot convert.
        """
        try:
            scalar = out.dtype.type
            np.divide(db_buf, scalar(DspConstants.DB_AMP_FACTOR), out=out, casting="unsafe")
            np.power(scalar(DspConstants.DB_BASE), out, out=out)
            return True
        except Exception as exc:
            raise RuntimeError("DspUnitConverter.s_DbToLinearInto failed") from exc
        finally:
            pass

    @staticmethod
    def s_MsToSamples(time_ms: float, sample_rate: int) -> int:
        """Return the nearest whole number of samples for a time; never negative."""
        try:
            return max(0, round(float(time_ms) * float(sample_rate) / DspBaseConstants.MS_PER_SEC))
        except Exception:
            return 0
        finally:
            pass

    @staticmethod
    def s_SamplesToMs(samples: float, sample_rate: float) -> float:
        """Return how many milliseconds a number of samples lasts; 0.0 without a sample rate."""
        try:
            if sample_rate <= 0:
                return DspConstants.ZERO
            return float(samples) * DspBaseConstants.MS_PER_SEC / float(sample_rate)
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    @staticmethod
    def s_TimeMsToCoeff(ms: float, sample_rate: int) -> float:
        """Compute one-pole exponential smoothing coefficient alpha for ms."""
        try:
            if ms <= DspConstants.ZERO or sample_rate <= 0:
                return DspConstants.ZERO
            tau_sec = float(ms) / DspBaseConstants.MS_PER_SEC
            return float(math.exp(-DspConstants.UNITY / (float(sample_rate) * tau_sec)))
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    @staticmethod
    def s_StepToCoeff(step_s: float, time_s: float) -> float:
        """One-pole coefficient exp(-step / time) for code that steps per block or per hop.

        It is the share of the previous value, as OnePoleSmoother.s_Blend takes it. Both
        arguments use the same unit; 0.0 (no smoothing) without a positive time.
        """
        try:
            if time_s <= DspConstants.ZERO:
                return DspConstants.ZERO
            return math.exp(-step_s / time_s)
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    @staticmethod
    def s_SanitizeInto(src: np.ndarray, dst: np.ndarray) -> int:
        """Copy src into pre-allocated dst while scrubbing NaN/Inf to zero."""
        try:
            if src is None or dst is None:
                return 0
            n = int(src.shape[0])
            if n <= 0:
                return 0
            src_view = src[:n]
            dst_view = dst[:n]
            finite_mask = np.isfinite(src_view)
            scrubbed = n - int(np.count_nonzero(finite_mask))
            np.copyto(dst_view, src_view, casting="unsafe")
            if scrubbed:
                dst_view[~finite_mask] = DspConstants.ZERO
            return scrubbed
        except Exception:
            return 0
        finally:
            pass
