"""Magnitude response of an SOS cascade."""

import numpy as np

from src.dsp_math.dsp_unit_converter import DspUnitConverter


class SosResponseEvaluator:
    """Computes what a filter cascade does to each frequency, for curves and fitting."""

    MAG_FLOOR: float = 1e-300

    @staticmethod
    def s_MagnitudeDb(sos: np.ndarray, freqs_hz: np.ndarray, sample_rate: int) -> np.ndarray:
        """Return the cascade magnitude in dB at freqs_hz (configuration / telemetry use)."""
        try:
            if sample_rate <= 0:
                raise ValueError("sample_rate must be positive")
            # w: angle per sample; z1, z2: delay by one and two samples at that angle
            w = 2.0 * np.pi * np.asarray(freqs_hz, dtype=np.float64) / float(sample_rate)
            z1 = np.exp(-1j * w)
            z2 = z1 * z1
            total = np.zeros(w.shape, dtype=np.float64)
            # Section order: b0, b1, b2, a0, a1, a2 (see BiquadSosCascade.SOS_COLUMNS).
            for b0, b1, b2, a0, a1, a2 in np.asarray(sos, dtype=np.float64):
                num = b0 + b1 * z1 + b2 * z2
                den = a0 + a1 * z1 + a2 * z2
                if np.any(den == 0):
                    raise ValueError("SOS denominator is zero on the unit circle")
                mag = np.maximum(np.abs(num / den), SosResponseEvaluator.MAG_FLOOR)
                total += DspUnitConverter.s_AmpToDbArray(mag)
            return total
        except Exception as exc:
            raise RuntimeError("SosResponseEvaluator.s_MagnitudeDb failed") from exc
        finally:
            pass
