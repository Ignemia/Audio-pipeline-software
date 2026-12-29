"""Unit tests for AudioFormatAdapter PCM decoding and sanitization."""

import numpy as np

from src.dsp_math import AudioFormatAdapter, InputSampleType, SampleSanitizer


class TestAudioFormatAdapter:
    """Verifies int16, int24, stereo downmix, and NaN/Inf sanitization."""

    def test_int16_and_stereo_downmix(self) -> None:
        """Verify int16 stereo arrays convert to normalized float32 mono."""
        try:
            stereo_i16 = np.array([[16384, 0], [-32768, -32768]], dtype=np.int16)
            mono = AudioFormatAdapter.s_ToFloat32Mono(stereo_i16, InputSampleType.INT16)
            assert mono.dtype == np.float32
            assert mono.shape == (2,)
            np.testing.assert_allclose(
                mono, np.array([0.25, -1.0], dtype=np.float32), atol=1e-4
            )
        except Exception:
            raise
        finally:
            pass

    def test_int24_little_endian_decoding(self) -> None:
        """Verify packed 24-bit little-endian samples decode to normalized float32."""
        try:
            raw = b"\x00\x00\x40\x00\x00\x80"
            decoded = AudioFormatAdapter.s_Int24BytesToFloat32(raw)
            assert decoded.dtype == np.float32
            np.testing.assert_allclose(
                decoded, np.array([0.5, -1.0], dtype=np.float32), atol=1e-5
            )
        except Exception:
            raise
        finally:
            pass

    def test_nan_inf_and_clipping_sanitization(self) -> None:
        """Verify non-finite values zero out and out-of-range samples clip to [-1, 1]."""
        try:
            dirty = np.array([np.nan, np.inf, -np.inf, 2.5, -3.0, 0.25], dtype=np.float32)
            clean = SampleSanitizer.s_SanitizeNonFinite(dirty)
            assert np.all(np.isfinite(clean))
            np.testing.assert_array_equal(
                clean,
                np.array([0.0, 1.0, -1.0, 1.0, -1.0, 0.25], dtype=np.float32),
            )
        except Exception:
            raise
        finally:
            pass
