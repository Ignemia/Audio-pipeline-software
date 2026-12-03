"""dB/linear conversion, time-constant conversion, and zero-allocation sanitizing."""

import math

import numpy as np

from src.dsp_math.constants import DspConstants
from src.dsp_math.primitive_constants import DspPrimitiveConstants


class DspUnitConverter:
    """Pure class-encapsulated dB/linear math, time-constant conversion, and zero-alloc sanitizing.
    """

    @classmethod
    def db_to_linear(cls, db: float) -> float:
        """Convert decibels to linear amplitude."""
        return float(DspConstants.DB_BASE ** (float(db) / DspConstants.DB_AMP_FACTOR))

    @classmethod
    def linear_to_db(
        cls,
        linear: float,
        floor_db: float = DspPrimitiveConstants.DEFAULT_FLOOR_DB,
    ) -> float:
        """Convert linear amplitude to decibels clamped by floor_db."""
        mag = max(abs(float(linear)), DspPrimitiveConstants.EPSILON)
        val = DspConstants.DB_AMP_FACTOR * math.log10(mag)
        return float(val if val > floor_db else floor_db)

    @classmethod
    def power_ratio_to_db(
        cls, ratio: float, min_ratio: float = DspPrimitiveConstants.EPSILON
    ) -> float:
        """Convert a power ratio to decibels: 10*log10(max(min_ratio, ratio))."""
        return float(DspConstants.DB_POWER_FACTOR * math.log10(max(min_ratio, float(ratio))))

    @classmethod
    def amp_to_db_into(
        cls,
        work: np.ndarray,
        out: np.ndarray,
        epsilon: float,
        floor_db: float,
        ceil_db: float,
    ) -> bool:
        """In place: out = clip(20*log10(max(|work|, epsilon)), floor_db, ceil_db). work is
        overwritten.
        """
        scalar = work.dtype.type
        np.abs(work, out=work)
        np.maximum(work, scalar(epsilon), out=work)
        np.log10(work, out=work)
        np.multiply(work, scalar(DspConstants.DB_AMP_FACTOR), out=work)
        np.clip(work, scalar(floor_db), scalar(ceil_db), out=out)
        return True

    @classmethod
    def power_to_db_into(
        cls,
        power: np.ndarray,
        epsilon: float,
        floor_db: float,
        ceil_db: float,
    ) -> bool:
        """In place: power = clip(10*log10(max(power, epsilon)), floor_db, ceil_db)."""
        np.maximum(power, epsilon, out=power)
        np.log10(power, out=power)
        np.multiply(power, DspConstants.DB_POWER_FACTOR, out=power)
        np.clip(power, floor_db, ceil_db, out=power)
        return True

    @classmethod
    def db_to_linear_into(cls, db_buf: np.ndarray, out: np.ndarray) -> bool:
        """Out-of-place zero-alloc conversion: out = 10**(db_buf / 20.0)."""
        scalar = out.dtype.type
        np.divide(db_buf, scalar(DspConstants.DB_AMP_FACTOR), out=out, casting="unsafe")
        np.power(scalar(DspConstants.DB_BASE), out, out=out)
        return True

    @classmethod
    def time_ms_to_coeff(cls, ms: float, sample_rate: int) -> float:
        """Compute one-pole exponential smoothing coefficient alpha for ms time constant."""
        if ms <= DspConstants.ZERO or sample_rate <= 0:
            return DspConstants.ZERO
        tau_sec = float(ms) / DspConstants.MS_PER_SEC
        return float(math.exp(-DspConstants.UNITY / (float(sample_rate) * tau_sec)))

    @classmethod
    def sanitize_into(cls, src: np.ndarray, dst: np.ndarray) -> int:
        """Copy src into pre-allocated dst while scrubbing any NaN or Inf values to zero."""
        n = int(src.shape[0])
        if n <= 0:
            return 0
        src_view = src[:n]
        dst_view = dst[:n]
        finite_mask = np.isfinite(src_view)
        if bool(np.all(finite_mask)):
            np.copyto(dst_view, src_view, casting="unsafe")
            return 0
        scrubbed = n - int(np.count_nonzero(finite_mask))
        np.copyto(dst_view, src_view, casting="unsafe")
        dst_view[~finite_mask] = DspConstants.ZERO
        return scrubbed
