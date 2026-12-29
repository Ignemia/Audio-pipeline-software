"""Closed-form float64 Butterworth / variable-Q high-pass SOS designer for orders 1..4."""

import math

import numpy as np

from src.dsp_math.biquad_sos_cascade import BiquadSosCascade
from src.dsp_math.dsp_constants import DspConstants


class HighPassSosDesigner:
    """Prewarped bilinear 1st-order + RBJ biquad HPF sections in a fixed (2, 6) SOS matrix.

    Advanced Q law: only the dominant (highest-Q) stage is scaled by rho = q_eff * sqrt(2),
    which makes |H(fc)| equal q_eff for orders 2..4. Low-Q stage first, dominant stage last.
    """

    BUTTERWORTH_Q: float = 0.7071067811865475
    Q_3RD_STAGE2: float = 1.0
    Q_4TH_STAGE1: float = 0.5411961001461970
    Q_4TH_STAGE2: float = 1.3065629648763766
    FIXED_SOS_SECTIONS: int = 2
    MIN_ORDER: int = 1
    MAX_ORDER: int = 4

    @staticmethod
    def s_ClampCutoffHz(cutoff_hz: float, sample_rate: int, min_hz: float, max_hz: float) -> float:
        """Clamp cutoff_hz into [min_hz, min(max_hz, 0.45 * sample_rate)]."""
        try:
            upper = min(float(max_hz), HighPassSosDesigner.c_UpperCutoffHz(sample_rate))
            return max(float(min_hz), min(upper, float(cutoff_hz)))
        except Exception as exc:
            raise RuntimeError("HighPassSosDesigner.s_ClampCutoffHz failed") from exc
        finally:
            pass

    @staticmethod
    def c_UpperCutoffHz(sample_rate: int) -> float:
        """Return the highest cutoff this sample rate allows."""
        try:
            return DspConstants.MAX_CORNER_TO_SAMPLE_RATE * float(sample_rate)
        except Exception as exc:
            raise RuntimeError("HighPassSosDesigner.c_UpperCutoffHz failed") from exc
        finally:
            pass

    @staticmethod
    def c_DominantStageScale(q_eff: float) -> float:
        """Return rho = q_eff * sqrt(2), the dominant-stage Q multiplier."""
        try:
            return float(q_eff) * DspConstants.SQRT_TWO
        except Exception:
            return DspConstants.UNITY
        finally:
            pass

    @staticmethod
    def c_WriteIdentitySection(dst_row: np.ndarray) -> bool:
        """Write the pass-through section [1, 0, 0, 1, 0, 0] into dst_row."""
        try:
            # Section order: b0, b1, b2, a0, a1, a2 (see BiquadSosCascade.SOS_COLUMNS).
            unity, zero = DspConstants.UNITY, DspConstants.ZERO
            dst_row[:] = (unity, zero, zero, unity, zero, zero)
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_WriteFirstOrderHpf(cutoff_hz: float, sample_rate: int, dst_row: np.ndarray) -> bool:
        """Write the prewarped bilinear 1st-order HPF section into dst_row."""
        try:
            # k = tan(pi * fc / fs), the bilinear prewarp
            k = math.tan(math.pi * float(cutoff_hz) / float(sample_rate))
            norm = DspConstants.UNITY / (DspConstants.UNITY + k)
            # Section order: b0, b1, b2, a0, a1, a2 (see BiquadSosCascade.SOS_COLUMNS).
            a1 = (k - DspConstants.UNITY) * norm
            dst_row[:] = (norm, -norm, DspConstants.ZERO, DspConstants.UNITY, a1, DspConstants.ZERO)
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_WriteRbjBiquadHpf(
        cutoff_hz: float, q_factor: float, sample_rate: int, dst_row: np.ndarray
    ) -> bool:
        """Write the RBJ Audio EQ Cookbook 2nd-order HPF section into dst_row."""
        try:
            if q_factor <= DspConstants.ZERO:
                return False
            # w0 = corner in radians per sample, b0 = first numerator term (RBJ cookbook names)
            w0 = 2.0 * math.pi * float(cutoff_hz) / float(sample_rate)
            cos_w0 = math.cos(w0)
            alpha = math.sin(w0) / (2.0 * float(q_factor))
            inv_a0 = DspConstants.UNITY / (DspConstants.UNITY + alpha)
            b0 = (DspConstants.UNITY + cos_w0) * 0.5 * inv_a0
            # Section order: b0, b1, b2, a0, a1, a2 (see BiquadSosCascade.SOS_COLUMNS).
            a1 = -2.0 * cos_w0 * inv_a0
            a2 = (DspConstants.UNITY - alpha) * inv_a0
            dst_row[:] = (b0, -2.0 * b0, b0, DspConstants.UNITY, a1, a2)
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_BuildSosMatrixInto(
        cutoff_hz: float, order: int, q_eff: float, sample_rate: int, dst_sos: np.ndarray
    ) -> bool:
        """Fill the (2, 6) dst_sos for order 1..4 at cutoff_hz with effective Q q_eff."""
        try:
            if sample_rate <= 0 or cutoff_hz <= DspConstants.ZERO or q_eff <= DspConstants.ZERO:
                return False
            if order < HighPassSosDesigner.MIN_ORDER or order > HighPassSosDesigner.MAX_ORDER:
                return False
            designer = HighPassSosDesigner
            corner_hz = min(float(cutoff_hz), designer.c_UpperCutoffHz(sample_rate))
            rho = designer.c_DominantStageScale(q_eff)
            if order == 1:
                return designer.c_WriteIdentitySection(
                    dst_sos[0]
                ) and designer.c_WriteFirstOrderHpf(corner_hz, sample_rate, dst_sos[1])
            if order == 2:
                return designer.c_WriteIdentitySection(
                    dst_sos[0]
                ) and designer.c_WriteRbjBiquadHpf(corner_hz, q_eff, sample_rate, dst_sos[1])
            if order == 3:
                return designer.c_WriteFirstOrderHpf(
                    corner_hz, sample_rate, dst_sos[0]
                ) and designer.c_WriteRbjBiquadHpf(
                    corner_hz, designer.Q_3RD_STAGE2 * rho, sample_rate, dst_sos[1]
                )
            return designer.c_WriteRbjBiquadHpf(
                corner_hz, designer.Q_4TH_STAGE1, sample_rate, dst_sos[0]
            ) and designer.c_WriteRbjBiquadHpf(
                corner_hz, designer.Q_4TH_STAGE2 * rho, sample_rate, dst_sos[1]
            )
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_BuildSosMatrix(
        cutoff_hz: float, order: int, q_eff: float, sample_rate: int
    ) -> np.ndarray:
        """Return a new (2, 6) float64 SOS matrix (configuration and test use, allocates).

        Raises when the request is refused: a pass-through would be drawn as a real curve.
        """
        try:
            sos = np.zeros(
                (HighPassSosDesigner.FIXED_SOS_SECTIONS, BiquadSosCascade.SOS_COLUMNS),
                dtype=np.float64,
            )
            if not HighPassSosDesigner.s_BuildSosMatrixInto(
                cutoff_hz, order, q_eff, sample_rate, sos
            ):
                raise ValueError(
                    f"refused cutoff {cutoff_hz} Hz, order {order}, Q {q_eff}, rate {sample_rate}"
                )
            return sos
        except Exception as exc:
            raise RuntimeError("HighPassSosDesigner.s_BuildSosMatrix failed") from exc
        finally:
            pass
