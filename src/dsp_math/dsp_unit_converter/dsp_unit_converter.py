"""dB/linear and time-constant conversion."""

import math
from typing import TypeVar

import numpy as np

from src.dsp_core import TimeUnitConstants
from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants

TNumber = TypeVar("TNumber", int, float)


class DspUnitConverter:
    """dB/linear math and time-constant conversion; raises when a value cannot be converted."""

    @staticmethod
    def s_DbToLinear(db: float) -> float:
        """Convert decibels to linear amplitude."""
        try:
            return float(DspConstants.DB_BASE ** (float(db) / DspConstants.DB_AMP_FACTOR))
        except Exception as exc:
            raise RuntimeError("DspUnitConverter.s_DbToLinear failed") from exc
        finally:
            pass

    @staticmethod
    def s_Clamp(value: TNumber, low: TNumber, high: TNumber) -> TNumber:
        """Return value kept within [low, high]; low wins if the limits cross."""
        try:
            return max(low, min(high, value))
        except Exception as exc:
            raise RuntimeError("DspUnitConverter.s_Clamp failed") from exc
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
        except Exception as exc:
            raise RuntimeError("DspUnitConverter.s_LinearToDb failed") from exc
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
        except Exception as exc:
            raise RuntimeError("DspUnitConverter.s_PowerRatioToDb failed") from exc
        finally:
            pass

    @staticmethod
    def s_AmpToDbInto(
        source: np.ndarray,
        out: np.ndarray,
        epsilon: float,
        floor_db: float,
        ceil_db: float,
    ) -> bool:
        """out = clip(20*log10(max(|source|, epsilon)), floor_db, ceil_db).

        source stays unchanged unless it is out. Computed in the dtype of out. Raises when it
        cannot convert, so no caller goes on with the last block's values.
        """
        try:
            scalar = out.dtype.type
            np.abs(source, out=out)
            np.maximum(out, scalar(epsilon), out=out)
            np.log10(out, out=out)
            np.multiply(out, scalar(DspConstants.DB_AMP_FACTOR), out=out)
            np.clip(out, scalar(floor_db), scalar(ceil_db), out=out)
            return True
        except Exception as exc:
            raise RuntimeError("DspUnitConverter.s_AmpToDbInto failed") from exc
        finally:
            pass

    @staticmethod
    def s_PowerToDbInto(
        source: np.ndarray,
        out: np.ndarray,
        epsilon: float,
        floor_db: float,
        ceil_db: float,
    ) -> bool:
        """out = clip(10*log10(max(source, epsilon)), floor_db, ceil_db).

        source stays unchanged unless it is out. Raises when it cannot convert.
        """
        try:
            np.maximum(source, epsilon, out=out)
            np.log10(out, out=out)
            np.multiply(out, DspConstants.DB_POWER_FACTOR, out=out)
            np.clip(out, floor_db, ceil_db, out=out)
            return True
        except Exception as exc:
            raise RuntimeError("DspUnitConverter.s_PowerToDbInto failed") from exc
        finally:
            pass

    @staticmethod
    def s_AmpToDbArray(source: np.ndarray) -> np.ndarray:
        """Return 20*log10(source) as a new array, without floor or ceiling.

        source must be above zero. For configuration and telemetry, not the audio thread.
        """
        try:
            return DspConstants.DB_AMP_FACTOR * np.log10(source)
        except Exception as exc:
            raise RuntimeError("DspUnitConverter.s_AmpToDbArray failed") from exc
        finally:
            pass

    @staticmethod
    def s_DbToLinearInto(source: np.ndarray, out: np.ndarray) -> bool:
        """out = 10**(source / 20.0), without allocating.

        source stays unchanged unless it is out. Raises when it cannot convert.
        """
        try:
            scalar = out.dtype.type
            np.divide(source, scalar(DspConstants.DB_AMP_FACTOR), out=out, casting="unsafe")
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
            return max(0, round(float(time_ms) * float(sample_rate) / TimeUnitConstants.MS_PER_SEC))
        except Exception as exc:
            raise RuntimeError("DspUnitConverter.s_MsToSamples failed") from exc
        finally:
            pass

    @staticmethod
    def s_MsToSampleSpan(time_ms: float, sample_rate: int) -> float:
        """Return a time in samples without rounding, for ramps and rates."""
        try:
            return float(time_ms) * float(sample_rate) / TimeUnitConstants.MS_PER_SEC
        except Exception as exc:
            raise RuntimeError("DspUnitConverter.s_MsToSampleSpan failed") from exc
        finally:
            pass

    @staticmethod
    def s_SamplesToMs(samples: float, sample_rate: float) -> float:
        """Return how many milliseconds a number of samples lasts; 0.0 without a sample rate."""
        try:
            if sample_rate <= 0:
                return DspConstants.ZERO
            return float(samples) * TimeUnitConstants.MS_PER_SEC / float(sample_rate)
        except Exception as exc:
            raise RuntimeError("DspUnitConverter.s_SamplesToMs failed") from exc
        finally:
            pass

    @staticmethod
    def s_TimeMsToCoeff(ms: float, sample_rate: int) -> float:
        """Compute one-pole exponential smoothing coefficient alpha for ms."""
        try:
            if ms <= DspConstants.ZERO or sample_rate <= 0:
                return DspConstants.ZERO
            tau_sec = float(ms) / TimeUnitConstants.MS_PER_SEC
            return float(math.exp(-DspConstants.UNITY / (float(sample_rate) * tau_sec)))
        except Exception as exc:
            raise RuntimeError("DspUnitConverter.s_TimeMsToCoeff failed") from exc
        finally:
            pass

    @staticmethod
    def s_PowerFallDbPerS(ms: float) -> float:
        """Return how fast a one-pole power average with time constant ms falls without input."""
        try:
            fall_db = DspConstants.DB_POWER_FACTOR / math.log(DspConstants.DB_BASE)  # per constant
            return fall_db * TimeUnitConstants.MS_PER_SEC / ms
        except Exception as exc:
            raise RuntimeError("DspUnitConverter.s_PowerFallDbPerS failed") from exc
        finally:
            pass

    @staticmethod
    def s_MsToHops(time_ms: float, sample_rate: int, hop_samples: int) -> float:
        """Return a time in processing hops without rounding; 0.0 without a rate or a hop."""
        try:
            hop_ms = DspUnitConverter.s_SamplesToMs(hop_samples, sample_rate)
            if hop_ms <= DspConstants.ZERO:
                return DspConstants.ZERO
            return float(time_ms) / hop_ms
        except Exception as exc:
            raise RuntimeError("DspUnitConverter.s_MsToHops failed") from exc
        finally:
            pass

    @staticmethod
    def s_Rt60ToCoeff(rt60_ms: float, hop_samples: int, sample_rate: int) -> float:
        """Share of the reverberant AMPLITUDE left after one hop, for a 60 dB decay in rt60_ms.

        A power or a power spectrum needs s_Rt60ToPowerCoeff.
        """
        try:
            rt60_sec = rt60_ms / TimeUnitConstants.MS_PER_SEC
            return DspUnitConverter.s_StepToCoeff(
                DspConstants.RT60_LN1000 * float(hop_samples), float(sample_rate) * rt60_sec
            )
        except Exception as exc:
            raise RuntimeError("DspUnitConverter.s_Rt60ToCoeff failed") from exc
        finally:
            pass

    @staticmethod
    def s_Rt60ToPowerCoeff(rt60_ms: float, hop_samples: int, sample_rate: int) -> float:
        """Share of the reverberant POWER left after one hop, for a 60 dB decay in rt60_ms."""
        try:
            amplitude_share = DspUnitConverter.s_Rt60ToCoeff(rt60_ms, hop_samples, sample_rate)
            return amplitude_share * amplitude_share
        except Exception as exc:
            raise RuntimeError("DspUnitConverter.s_Rt60ToPowerCoeff failed") from exc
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
        except Exception as exc:
            raise RuntimeError("DspUnitConverter.s_StepToCoeff failed") from exc
        finally:
            pass
