"""C1 quadratic soft-knee downward GR, 3-zone upward lift, and transfer curve sampler."""

import math

import numpy as np

from src.dsp_math import DspConstants
from src.dsp_nodes.compressor.compressor_constants import CompressorConstants
from src.dsp_nodes.compressor.effective_compressor_profile import EffectiveCompressorProfile


class SoftKneeGainComputer:
    """Stateless vectorized C1 soft-knee downward gain computer & 3-zone upward booster."""

    MIN_TAPER_SPAN_DB: float = 1e-6

    @staticmethod
    def s_ComputeDownwardGrInto(
        x_db: np.ndarray,
        out_gr: np.ndarray,
        n: int,
        thresh_db: float,
        ratio: float,
        knee_db: float,
    ) -> int:
        """Compute non-negative downward gain reduction demand x_L[n] >= 0 into out_gr[:n]."""
        try:
            if n <= 0:
                return 0
            if ratio <= DspConstants.UNITY:
                out_gr[:n].fill(DspConstants.ZERO)
                return n
            inv_slope = DspConstants.UNITY - (DspConstants.UNITY / float(ratio))
            x_view = x_db[:n]
            delta = x_view - float(thresh_db)
            if knee_db <= DspConstants.ZERO:
                gr = np.where(delta > DspConstants.ZERO, inv_slope * delta, DspConstants.ZERO)
            else:
                half_w = DspConstants.HALF * float(knee_db)
                two_w = CompressorConstants.TWO_FACTOR * float(knee_db)
                mid = inv_slope * np.square(delta + half_w) / two_w
                above = inv_slope * delta
                gr = np.where(
                    delta < -half_w,
                    DspConstants.ZERO,
                    np.where(delta > half_w, above, mid),
                )
            np.maximum(gr, DspConstants.ZERO, out=gr)
            np.copyto(out_gr[:n], gr, casting="unsafe")
            return n
        except Exception as exc:
            raise RuntimeError(f"Downward GR calculation failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_ComputeUpwardBoostInto(
        rms_db: np.ndarray,
        out_up: np.ndarray,
        n: int,
        max_boost_db: float,
        ratio_up: float,
        thresh_up_db: float,
        floor_db: float = CompressorConstants.UPWARD_FLOOR_DB,
        cutoff_db: float = CompressorConstants.UPWARD_CUTOFF_DB,
    ) -> int:
        """Compute 3-zone noise-safe raised-cosine upward boost (>= 0 dB) into out_up[:n]."""
        try:
            if n <= 0:
                return 0
            if max_boost_db <= DspConstants.ZERO or ratio_up <= DspConstants.UNITY:
                out_up[:n].fill(DspConstants.ZERO)
                return n
            slope_up = DspConstants.UNITY - (DspConstants.UNITY / float(ratio_up))
            x_view = rms_db[:n]
            raw = np.minimum(
                float(max_boost_db),
                slope_up * np.maximum(DspConstants.ZERO, float(thresh_up_db) - x_view),
            )
            span = max(
                SoftKneeGainComputer.MIN_TAPER_SPAN_DB, float(floor_db) - float(cutoff_db)
            )
            phase = np.clip(
                (x_view - float(cutoff_db)) / span, DspConstants.ZERO, DspConstants.UNITY
            )
            taper = DspConstants.HALF * (DspConstants.UNITY - np.cos(math.pi * phase))
            boost = np.where(x_view >= float(thresh_up_db), DspConstants.ZERO, taper * raw)
            np.maximum(boost, DspConstants.ZERO, out=boost)
            np.copyto(out_up[:n], boost, casting="unsafe")
            return n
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
            pts = max(2, num_points)
            x_vals = np.linspace(
                CompressorConstants.CURVE_MIN_DB,
                CompressorConstants.CURVE_MAX_DB,
                pts,
                dtype=np.float64,
            )
            gr = np.zeros(pts, dtype=np.float64)
            up = np.zeros(pts, dtype=np.float64)
            SoftKneeGainComputer.s_ComputeDownwardGrInto(
                x_vals, gr, pts, profile.m_thresh_db, profile.m_ratio, profile.m_knee_db
            )
            SoftKneeGainComputer.s_ComputeUpwardBoostInto(
                x_vals,
                up,
                pts,
                profile.m_upward_max_db,
                profile.m_upward_ratio,
                profile.m_upward_thresh_db,
                profile.m_upward_floor_db,
                profile.m_upward_cutoff_db,
            )
            y_vals = x_vals - gr + up + profile.m_makeup_db
            return [
                [round(float(x_vals[i]), 2), round(float(y_vals[i]), 2)]
                for i in range(pts)
            ]
        except Exception:
            return []
        finally:
            pass

