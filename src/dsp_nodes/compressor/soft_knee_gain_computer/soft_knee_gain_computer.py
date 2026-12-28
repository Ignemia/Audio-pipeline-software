"""3-zone upward lift below the threshold."""

import math

import numpy as np

from src.dsp_math import DspConstants
from src.dsp_nodes.compressor.compressor_constants import CompressorConstants


class SoftKneeGainComputer:
    """Stateless vectorized 3-zone upward booster."""

    @staticmethod
    def s_ComputeUpwardBoostInto(
        rms_db: np.ndarray,
        out_up: np.ndarray,
        block_length: int,
        max_boost_db: float,
        ratio_up: float,
        thresh_up_db: float,
        floor_db: float = CompressorConstants.UPWARD_FLOOR_DB,
        cutoff_db: float = CompressorConstants.UPWARD_CUTOFF_DB,
        *,
        scratch: np.ndarray,
        mask: np.ndarray,
    ) -> int:
        """Compute 3-zone raised-cosine upward boost (>= 0 dB) into out_up[:block_length].

        Nothing is allocated. out_up must not alias rms_db; scratch and mask are as in
        SoftKneeCurve.s_ReductionInto.
        """
        try:
            if block_length <= 0:
                return 0
            if max_boost_db <= DspConstants.ZERO or ratio_up <= DspConstants.UNITY:
                out_up[:block_length].fill(DspConstants.ZERO)
                return block_length
            slope_up = DspConstants.UNITY - (DspConstants.UNITY / float(ratio_up))
            work, taper = out_up[:block_length], scratch[:block_length]
            selected = mask[:block_length]
            x_view = rms_db[:block_length]
            np.subtract(float(thresh_up_db), x_view, out=work)
            np.maximum(DspConstants.ZERO, work, out=work)
            np.multiply(slope_up, work, out=work)
            np.minimum(float(max_boost_db), work, out=work)
            span = max(
                CompressorConstants.MIN_TAPER_SPAN_DB, float(floor_db) - float(cutoff_db)
            )
            np.subtract(x_view, float(cutoff_db), out=taper)
            np.divide(taper, span, out=taper)
            np.clip(taper, DspConstants.ZERO, DspConstants.UNITY, out=taper)
            np.multiply(math.pi, taper, out=taper)
            np.cos(taper, out=taper)
            np.subtract(DspConstants.UNITY, taper, out=taper)
            np.multiply(DspConstants.HALF, taper, out=taper)
            np.multiply(taper, work, out=work)
            np.greater_equal(x_view, float(thresh_up_db), out=selected)
            np.copyto(work, DspConstants.ZERO, where=selected)
            np.maximum(work, DspConstants.ZERO, out=work)
            return block_length
        except Exception as exc:
            raise RuntimeError(f"Upward boost calculation failed: {exc}") from exc
        finally:
            pass
