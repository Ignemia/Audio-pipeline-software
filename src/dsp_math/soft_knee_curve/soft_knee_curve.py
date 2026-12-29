"""C1 quadratic soft-knee downward gain reduction, for blocks and single levels."""

import numpy as np

from src.dsp_math.dsp_constants import DspConstants


class SoftKneeCurve:
    """Stateless C1 soft-knee downward gain computer."""

    @staticmethod
    def s_ReductionInto(
        x_db: np.ndarray,
        out_gr: np.ndarray,
        block_length: int,
        thresh_db: float,
        ratio: float,
        knee_db: float,
        scratch: np.ndarray,
        mask: np.ndarray,
    ) -> int:
        """Compute downward GR demand x_L[n] >= 0 into out_gr[:block_length] without allocating.

        out_gr must not alias x_db. out_gr and scratch have the dtype of x_db and mask is
        bool; all need >= block_length samples.
        """
        try:
            if block_length <= 0:
                return 0
            if ratio <= DspConstants.UNITY:
                out_gr[:block_length].fill(DspConstants.ZERO)
                return block_length
            inv_slope = DspConstants.UNITY - (DspConstants.UNITY / float(ratio))
            work, tmp, selected = out_gr[:block_length], scratch[:block_length], mask[:block_length]
            np.subtract(x_db[:block_length], float(thresh_db), out=work)
            if knee_db <= DspConstants.ZERO:
                np.greater(work, DspConstants.ZERO, out=selected)
                np.multiply(inv_slope, work, out=work)
                np.logical_not(selected, out=selected)
                np.copyto(work, DspConstants.ZERO, where=selected)
            else:
                half_w = DspConstants.HALF * float(knee_db)
                two_w = 2.0 * float(knee_db)
                np.add(work, half_w, out=tmp)
                np.square(tmp, out=tmp)
                np.multiply(inv_slope, tmp, out=tmp)
                np.divide(tmp, two_w, out=tmp)
                np.less(work, -half_w, out=selected)
                np.copyto(tmp, DspConstants.ZERO, where=selected)
                np.greater(work, half_w, out=selected)
                np.logical_not(selected, out=selected)
                np.multiply(inv_slope, work, out=work)
                np.copyto(work, tmp, where=selected)
            np.maximum(work, DspConstants.ZERO, out=work)
            return block_length
        except Exception as exc:
            raise RuntimeError(f"Downward GR calculation failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_ReductionDb(thresh_db: float, ratio: float, knee_db: float, level_db: float) -> float:
        """Compute the same gain reduction (dB >= 0) for one level, without arrays."""
        try:
            if ratio <= DspConstants.UNITY:
                return DspConstants.ZERO
            inv_slope = DspConstants.UNITY - (DspConstants.UNITY / float(ratio))
            delta = float(level_db) - float(thresh_db)
            if knee_db <= DspConstants.ZERO:
                return (
                    max(DspConstants.ZERO, inv_slope * delta)
                    if delta > DspConstants.ZERO
                    else DspConstants.ZERO
                )
            half_w = DspConstants.HALF * float(knee_db)
            if delta < -half_w:
                return DspConstants.ZERO
            if delta > half_w:
                return max(DspConstants.ZERO, inv_slope * delta)
            return max(
                DspConstants.ZERO,
                inv_slope
                * ((delta + half_w) ** 2)
                / (2.0 * float(knee_db)),
            )
        except Exception as exc:  # 0 dB would read as "nothing to reduce"
            raise RuntimeError("SoftKneeCurve.s_ReductionDb failed") from exc
        finally:
            pass
