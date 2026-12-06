"""Unit tests for FftEngine roundtrip and WindowFactory periodic Hann COLA property."""

import numpy as np

from src.dsp_math import FftEngine, WindowFactory
from tests.support.math_test_constants import MathTestConstants


class TestFftAndWindow:
    """FFT wrapper and periodic Hann."""

    def test_roundtrip_identity(self) -> None:
        """Verify RFFT followed by IRFFT reconstructs random signal."""
        try:
            x = (
                np.random.default_rng(1)
                .normal(size=MathTestConstants.FFT_N)
                .astype(np.float32)
            )
            y = FftEngine.s_Irfft(
                FftEngine.s_Rfft(x, n=MathTestConstants.FFT_N), n=MathTestConstants.FFT_N
            )
            np.testing.assert_allclose(y, x, atol=1e-5)
        except Exception:
            raise
        finally:
            pass

    def test_periodic_hann_is_cola_at_half_overlap(self) -> None:
        """Verify periodic Hann satisfies 50% overlap constant overlap-add."""
        try:
            w = WindowFactory.s_HannPeriodic(MathTestConstants.FFT_N)
            half = MathTestConstants.FFT_N // 2
            np.testing.assert_allclose(w[:half] + w[half:], np.ones(half), atol=1e-12)
        except Exception:
            raise
        finally:
            pass
