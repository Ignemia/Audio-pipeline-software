"""M14 T02: reported magnitude of a cascade (EQ-R2)."""

import numpy as np
from scipy import signal

from src.dsp_math import SosResponseEvaluator


class TestSosResponseEvaluator:
    """Against SciPy's frequency response."""

    def test_matches_scipy(self) -> None:
        """Same magnitude in dB for a band-pass cascade."""
        try:
            sos = signal.butter(6, [300.0, 3000.0], btype="bandpass", fs=48000, output="sos")
            freqs = np.geomspace(100.0, 10000.0, 64)
            _, h = signal.sosfreqz(sos, worN=freqs, fs=48000)
            np.testing.assert_allclose(
                SosResponseEvaluator.s_MagnitudeDb(sos, freqs, 48000),
                20.0 * np.log10(np.abs(h)),
                atol=1e-6,
            )
        except Exception:
            raise
        finally:
            pass
