"""Closed-form Butterworth low-pass sections of order 4, counterpart of HighPassSosDesigner."""

import math

import numpy as np

from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.high_pass_sos_designer import HighPassSosDesigner


class LowPassSosDesigner:
    """RBJ Audio EQ Cookbook low-pass biquads in the same (2, 6) layout as the high-pass."""

    @staticmethod
    def s_WriteRbjBiquadLpf(
        cutoff_hz: float, q_factor: float, sample_rate: int, dst_row: np.ndarray
    ) -> bool:
        """Write one second-order low-pass section into dst_row."""
        try:
            if q_factor <= DspConstants.ZERO:
                return False
            w0 = 2.0 * math.pi * float(cutoff_hz) / float(sample_rate)
            cos_w0 = math.cos(w0)
            alpha = math.sin(w0) / (2.0 * float(q_factor))
            inv_a0 = DspConstants.UNITY / (DspConstants.UNITY + alpha)
            b0 = (DspConstants.UNITY - cos_w0) * 0.5 * inv_a0
            dst_row[0] = b0
            dst_row[1] = 2.0 * b0
            dst_row[2] = b0
            dst_row[3] = DspConstants.UNITY
            dst_row[4] = -2.0 * cos_w0 * inv_a0
            dst_row[5] = (DspConstants.UNITY - alpha) * inv_a0
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_BuildSosMatrixInto(cutoff_hz: float, sample_rate: int, dst_sos: np.ndarray) -> bool:
        """Fill the (2, 6) dst_sos with an order-4 Butterworth low-pass at cutoff_hz."""
        try:
            if sample_rate <= 0 or cutoff_hz <= DspConstants.ZERO:
                return False
            highest = HighPassSosDesigner.MAX_NYQUIST_RATIO * float(sample_rate)
            cutoff = min(float(cutoff_hz), highest)
            return LowPassSosDesigner.s_WriteRbjBiquadLpf(
                cutoff, HighPassSosDesigner.Q_4TH_STAGE1, sample_rate, dst_sos[0]
            ) and LowPassSosDesigner.s_WriteRbjBiquadLpf(
                cutoff, HighPassSosDesigner.Q_4TH_STAGE2, sample_rate, dst_sos[1]
            )
        except Exception:
            return False
        finally:
            pass
