"""Magnitude response of an SOS cascade."""

import numpy as np


class SosResponseEvaluator:
    """Computes what a filter cascade does to each frequency, for curves and fitting."""

    MAG_FLOOR: float = 1e-300
    DB_PER_DECADE: float = 20.0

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
            for row in np.asarray(sos, dtype=np.float64):
                num = row[0] + row[1] * z1 + row[2] * z2
                den = row[3] + row[4] * z1 + row[5] * z2
                if np.any(den == 0):
                    raise ValueError("SOS denominator is zero on the unit circle")
                mag = np.maximum(np.abs(num / den), SosResponseEvaluator.MAG_FLOOR)
                total += SosResponseEvaluator.DB_PER_DECADE * np.log10(mag)
            return total
        except Exception as exc:
            raise RuntimeError("SosResponseEvaluator.s_MagnitudeDb failed") from exc
        finally:
            pass
