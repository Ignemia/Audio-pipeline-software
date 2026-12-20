"""Closed-form float64 Butterworth / variable-Q high-pass SOS designer for orders 1..4."""

import math

import numpy as np

from src.dsp_math.dsp_constants import DspConstants


class HighPassSosDesigner:
    """Prewarped bilinear 1st-order + RBJ biquad HPF sections in a fixed (2, 6) SOS matrix.

    Advanced Q law: only the dominant (highest-Q) stage is scaled by rho = q_eff * sqrt(2),
    which makes |H(fc)| equal q_eff for orders 2..4. Low-Q stage first, dominant stage last.
    """

    BUTTERWORTH_Q: float = 0.7071067811865475
    SQRT_TWO: float = 1.4142135623730951
    Q_3RD_STAGE2: float = 1.0
    Q_4TH_STAGE1: float = 0.5411961001461970
    Q_4TH_STAGE2: float = 1.3065629648763766
    MAX_NYQUIST_RATIO: float = 0.45
    FIXED_SOS_SECTIONS: int = 2
    SOS_COLUMNS: int = 6
    MIN_ORDER: int = 1
    MAX_ORDER: int = 4
    MAG_FLOOR: float = 1e-300
    DB_PER_DECADE: float = 20.0

    @staticmethod
    def s_ClampCutoffHz(cutoff_hz: float, sample_rate: int, min_hz: float, max_hz: float) -> float:
        """Clamp cutoff_hz into [min_hz, min(max_hz, 0.45 * sample_rate)]."""
        try:
            upper = min(float(max_hz), HighPassSosDesigner.MAX_NYQUIST_RATIO * float(sample_rate))
            return max(float(min_hz), min(upper, float(cutoff_hz)))
        except Exception:
            return float(min_hz)
        finally:
            pass

    @staticmethod
    def s_DominantStageScale(q_eff: float) -> float:
        """Return rho = q_eff * sqrt(2), the dominant-stage Q multiplier."""
        try:
            return float(q_eff) * HighPassSosDesigner.SQRT_TWO
        except Exception:
            return DspConstants.UNITY
        finally:
            pass

    @staticmethod
    def s_WriteIdentitySection(dst_row: np.ndarray) -> bool:
        """Write the pass-through section [1, 0, 0, 1, 0, 0] into dst_row."""
        try:
            dst_row[0] = DspConstants.UNITY
            dst_row[1] = DspConstants.ZERO
            dst_row[2] = DspConstants.ZERO
            dst_row[3] = DspConstants.UNITY
            dst_row[4] = DspConstants.ZERO
            dst_row[5] = DspConstants.ZERO
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_WriteFirstOrderHpf(cutoff_hz: float, sample_rate: int, dst_row: np.ndarray) -> bool:
        """Write the prewarped bilinear 1st-order HPF section into dst_row."""
        try:
            k = math.tan(math.pi * float(cutoff_hz) / float(sample_rate))
            norm = DspConstants.UNITY / (DspConstants.UNITY + k)
            dst_row[0] = norm
            dst_row[1] = -norm
            dst_row[2] = DspConstants.ZERO
            dst_row[3] = DspConstants.UNITY
            dst_row[4] = (k - DspConstants.UNITY) * norm
            dst_row[5] = DspConstants.ZERO
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_WriteRbjBiquadHpf(
        cutoff_hz: float, q_factor: float, sample_rate: int, dst_row: np.ndarray
    ) -> bool:
        """Write the RBJ Audio EQ Cookbook 2nd-order HPF section into dst_row."""
        try:
            if q_factor <= DspConstants.ZERO:
                return False
            w0 = 2.0 * math.pi * float(cutoff_hz) / float(sample_rate)
            cos_w0 = math.cos(w0)
            alpha = math.sin(w0) / (2.0 * float(q_factor))
            inv_a0 = DspConstants.UNITY / (DspConstants.UNITY + alpha)
            b0 = (DspConstants.UNITY + cos_w0) * 0.5 * inv_a0
            dst_row[0] = b0
            dst_row[1] = -2.0 * b0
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
            fc = min(float(cutoff_hz), designer.MAX_NYQUIST_RATIO * float(sample_rate))
            rho = designer.s_DominantStageScale(q_eff)
            if order == 1:
                return designer.s_WriteIdentitySection(
                    dst_sos[0]
                ) and designer.s_WriteFirstOrderHpf(fc, sample_rate, dst_sos[1])
            if order == 2:
                return designer.s_WriteIdentitySection(
                    dst_sos[0]
                ) and designer.s_WriteRbjBiquadHpf(fc, q_eff, sample_rate, dst_sos[1])
            if order == 3:
                return designer.s_WriteFirstOrderHpf(
                    fc, sample_rate, dst_sos[0]
                ) and designer.s_WriteRbjBiquadHpf(
                    fc, designer.Q_3RD_STAGE2 * rho, sample_rate, dst_sos[1]
                )
            return designer.s_WriteRbjBiquadHpf(
                fc, designer.Q_4TH_STAGE1, sample_rate, dst_sos[0]
            ) and designer.s_WriteRbjBiquadHpf(
                fc, designer.Q_4TH_STAGE2 * rho, sample_rate, dst_sos[1]
            )
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_BuildSosMatrix(
        cutoff_hz: float, order: int, q_eff: float, sample_rate: int
    ) -> np.ndarray:
        """Return a new (2, 6) float64 SOS matrix (configuration and test use, allocates)."""
        try:
            sos = np.zeros(
                (HighPassSosDesigner.FIXED_SOS_SECTIONS, HighPassSosDesigner.SOS_COLUMNS),
                dtype=np.float64,
            )
            if not HighPassSosDesigner.s_BuildSosMatrixInto(
                cutoff_hz, order, q_eff, sample_rate, sos
            ):
                HighPassSosDesigner.s_WriteIdentitySection(sos[0])
                HighPassSosDesigner.s_WriteIdentitySection(sos[1])
            return sos
        except Exception as exc:
            raise RuntimeError("HighPassSosDesigner.s_BuildSosMatrix failed") from exc
        finally:
            pass

    @staticmethod
    def s_EvaluateMagnitudeDb(
        sos: np.ndarray, freqs_hz: np.ndarray, sample_rate: int
    ) -> np.ndarray:
        """Return the cascade magnitude in dB at freqs_hz (configuration / telemetry use)."""
        try:
            w = 2.0 * np.pi * np.asarray(freqs_hz, dtype=np.float64) / float(sample_rate)
            z1 = np.exp(-1j * w)
            z2 = z1 * z1
            total = np.zeros(w.shape[0], dtype=np.float64)
            for row in np.asarray(sos, dtype=np.float64):
                num = row[0] + row[1] * z1 + row[2] * z2
                den = row[3] + row[4] * z1 + row[5] * z2
                mag = np.maximum(np.abs(num / den), HighPassSosDesigner.MAG_FLOOR)
                total += HighPassSosDesigner.DB_PER_DECADE * np.log10(mag)
            return total
        except Exception as exc:
            raise RuntimeError("HighPassSosDesigner.s_EvaluateMagnitudeDb failed") from exc
        finally:
            pass
