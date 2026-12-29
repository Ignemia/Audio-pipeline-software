"""Matched bell (Vicanek 2016) and RBJ cookbook shelf sections."""

import math

import numpy as np

from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_unit_converter import DspUnitConverter
from src.dsp_math.enums import EqSectionKind


class EqSectionDesigner:
    """Writes one equalizer section [b0, b1, b2, 1, a1, a2] into a caller's row."""

    @staticmethod
    def s_WriteSection(
        kind: EqSectionKind,
        center_hz: float,
        gain_db: float,
        quality: float,
        sample_rate: int,
        row: np.ndarray,
    ) -> bool:
        """Write the section of one kind into row."""
        try:
            match kind:
                case EqSectionKind.BELL:
                    write_section = EqSectionDesigner.s_WriteMatchedBell
                case EqSectionKind.LOW_SHELF:
                    write_section = EqSectionDesigner.s_WriteLowShelf
                case EqSectionKind.HIGH_SHELF:
                    write_section = EqSectionDesigner.s_WriteHighShelf
                case _:
                    return False
            return write_section(float(center_hz), float(gain_db), float(quality), sample_rate, row)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_WriteMatchedBell(
        center_hz: float, gain_db: float, quality: float, sample_rate: int, row: np.ndarray
    ) -> bool:
        """Write a matched peaking section: analog poles, three matched magnitude points.

        A cut is the inverse of the boost of the same size (as in the analog prototype), which
        stays accurate near Nyquist; the matched numerator is minimum phase, so it inverts.
        """
        try:
            if not EqSectionDesigner.c_IsValidRequest(center_hz, gain_db, quality, sample_rate):
                return False
            # Names follow Vicanek 2016: a/b = filter coefficients, A/B = their squared-magnitude
            # terms (big_*), p0..p2 = frequency terms at the centre, r1/r2 = matching targets.
            w0 = EqSectionDesigner.c_AngularFrequency(center_hz, sample_rate)
            gain = DspUnitConverter.s_DbToLinear(abs(gain_db))
            damping = 1.0 / (2.0 * math.sqrt(gain) * quality)
            decay = math.exp(-damping * w0)
            if damping <= 1.0:
                a1 = -2.0 * decay * math.cos(math.sqrt(1.0 - damping * damping) * w0)
            else:
                a1 = -2.0 * decay * math.cosh(math.sqrt(damping * damping - 1.0) * w0)
            a2 = decay * decay
            p1 = math.sin(w0 / 2.0) ** 2
            p0 = 1.0 - p1
            p2 = 4.0 * p0 * p1
            big_a0 = (1.0 + a1 + a2) ** 2
            big_a1 = (1.0 - a1 + a2) ** 2
            big_a2 = -4.0 * a2
            r1 = (big_a0 * p0 + big_a1 * p1 + big_a2 * p2) * gain * gain
            r2 = (-big_a0 + big_a1 + 4.0 * (p0 - p1) * big_a2) * gain * gain
            big_b0 = big_a0
            big_b2 = (r1 - r2 * p1 - big_b0) / (4.0 * p1 * p1)
            big_b1 = r2 + big_b0 + 4.0 * (p1 - p0) * big_b2
            root0 = math.sqrt(big_b0)
            root1 = math.sqrt(max(big_b1, 0.0))
            half_sum = 0.5 * (root0 + root1)
            b0 = 0.5 * (half_sum + math.sqrt(max(half_sum * half_sum + big_b2, 0.0)))
            if b0 <= 0.0 or not math.isfinite(b0):
                return False
            zeros = (b0, 0.5 * (root0 - root1), -big_b2 / (4.0 * b0))
            poles = (1.0, a1, a2)
            top, bottom = (zeros, poles) if gain_db >= 0.0 else (poles, zeros)
            # Section order: b0, b1, b2, a0, a1, a2; dividing by a0 makes it 1.
            row[:] = (*top, *bottom)
            row /= bottom[0]
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_WriteLowShelf(
        center_hz: float, gain_db: float, quality: float, sample_rate: int, row: np.ndarray
    ) -> bool:
        """Write an RBJ low shelf into row."""
        try:
            return EqSectionDesigner.c_WriteShelf(
                center_hz, gain_db, quality, sample_rate, row, 1.0
            )
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_WriteHighShelf(
        center_hz: float, gain_db: float, quality: float, sample_rate: int, row: np.ndarray
    ) -> bool:
        """Write an RBJ high shelf into row."""
        try:
            return EqSectionDesigner.c_WriteShelf(
                center_hz, gain_db, quality, sample_rate, row, -1.0
            )
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_WriteShelf(
        center_hz: float,
        gain_db: float,
        quality: float,
        sample_rate: int,
        row: np.ndarray,
        side: float,
    ) -> bool:
        """RBJ shelf; side is +1 for the low shelf, -1 for the high one (mirrored signs)."""
        try:
            if not EqSectionDesigner.c_IsValidRequest(center_hz, gain_db, quality, sample_rate):
                return False
            # w0 = centre in radians per sample, a0 = common divisor (RBJ cookbook names).
            w0 = EqSectionDesigner.c_AngularFrequency(center_hz, sample_rate)
            # The cookbook's A is the square root of the shelf's gain, hence half the dB.
            amp = DspUnitConverter.s_DbToLinear(gain_db / 2.0)
            cos_w0 = math.cos(w0)
            beta = math.sqrt(amp) * math.sin(w0) / quality
            plus, minus = amp + 1.0, amp - 1.0
            a0 = plus + side * minus * cos_w0 + beta
            b0 = amp * (plus - side * minus * cos_w0 + beta) / a0
            b1 = side * 2.0 * amp * (minus - side * plus * cos_w0) / a0
            b2 = amp * (plus - side * minus * cos_w0 - beta) / a0
            a1 = -side * 2.0 * (minus + side * plus * cos_w0) / a0
            a2 = (plus + side * minus * cos_w0 - beta) / a0
            # Section order: b0, b1, b2, 1, a1, a2 (a0 is divided out).
            row[:] = (b0, b1, b2, 1.0, a1, a2)
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_IsValidRequest(
        center_hz: float, gain_db: float, quality: float, sample_rate: int
    ) -> bool:
        """Return True if a section can be designed from these settings."""
        try:
            return (
                math.isfinite(center_hz)
                and math.isfinite(gain_db)
                and math.isfinite(quality)
                and center_hz > 0.0
                and quality > 0.0
                and sample_rate > 0
            )
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_AngularFrequency(center_hz: float, sample_rate: int) -> float:
        """Radians per sample, kept below the usable top of the sample rate."""
        try:
            limit = DspConstants.MAX_CORNER_TO_SAMPLE_RATE * float(sample_rate)
            return 2.0 * math.pi * min(float(center_hz), limit) / float(sample_rate)
        except Exception:
            return 0.0
        finally:
            pass
