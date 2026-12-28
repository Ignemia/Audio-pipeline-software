"""C1 quadratic soft-knee downward GR, 3-zone upward lift, and transfer curve sampler."""

import math

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import DspConstants
from src.dsp_nodes.compressor.compressor_constants import CompressorConstants
from src.dsp_nodes.compressor.effective_compressor_profile import EffectiveCompressorProfile


class SoftKneeGainComputer:
    """Stateless vectorized C1 soft-knee downward gain computer & 3-zone upward booster."""

    @staticmethod
    def s_ComputeDownwardGrInto(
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
                two_w = CompressorConstants.TWO_FACTOR * float(knee_db)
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
        s_ComputeDownwardGrInto.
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

    @staticmethod
    def s_ComputeNominalGrDb(
        thresh_db: float,
        ratio: float,
        knee_db: float,
        ref_db: float = CompressorConstants.NOMINAL_SPEECH_REF_DBFS,
    ) -> float:
        """Compute exact scalar downward gain reduction (dB >= 0) at reference level."""
        try:
            if ratio <= DspConstants.UNITY:
                return DspConstants.ZERO
            inv_slope = DspConstants.UNITY - (DspConstants.UNITY / float(ratio))
            delta = float(ref_db) - float(thresh_db)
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
                / (CompressorConstants.TWO_FACTOR * float(knee_db)),
            )
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    @staticmethod
    def s_SampleTransferCurve(
        profile: EffectiveCompressorProfile,
        num_points: int = CompressorConstants.CURVE_POINTS,
    ) -> list[list[float]]:
        """Sample static input->output transfer curve in dBFS for UI visualization."""
        try:
            decimals = DspBaseConstants.TELEMETRY_DECIMALS
            point_count = max(2, num_points)
            x_vals = np.linspace(
                CompressorConstants.CURVE_MIN_DB,
                CompressorConstants.CURVE_MAX_DB,
                point_count,
                dtype=np.float64,
            )
            gain_reduction = np.zeros(point_count, dtype=np.float64)
            upward_boost = np.zeros(point_count, dtype=np.float64)
            scratch = np.zeros(point_count, dtype=np.float64)
            mask = np.zeros(point_count, dtype=np.bool_)
            SoftKneeGainComputer.s_ComputeDownwardGrInto(
                x_vals, gain_reduction, point_count,
                profile.m_thresh_db, profile.m_ratio, profile.m_knee_db,
                scratch, mask,
            )
            SoftKneeGainComputer.s_ComputeUpwardBoostInto(
                x_vals,
                upward_boost,
                point_count,
                profile.m_upward_max_db,
                profile.m_upward_ratio,
                CompressorConstants.UPWARD_THRESH_DB,
                scratch=scratch,
                mask=mask,
            )
            y_vals = x_vals - gain_reduction + upward_boost + profile.m_makeup_db
            return [
                [round(float(x_vals[i]), decimals), round(float(y_vals[i]), decimals)]
                for i in range(point_count)
            ]
        except Exception:
            return []
        finally:
            pass

