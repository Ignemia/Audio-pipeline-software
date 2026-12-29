"""Unit tests for AudioFormatAdapter PCM decoding and sanitization."""

import numpy as np
import pytest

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

    @pytest.mark.parametrize("channels", [1, 2, 4])
    def test_float32_driver_blocks_downmix_to_the_channel_mean(self, channels: int) -> None:
        """What the engine passes in: (frames, channels) float32 that it does not own."""
        try:
            block = np.random.default_rng(4).uniform(-0.9, 0.9, (64, channels))
            driver = block.astype(np.float32)
            driver[3, 0] = np.nan
            before = driver.copy()
            mono = AudioFormatAdapter.s_ToFloat32Mono(driver)
            assert mono.dtype == np.float32 and mono.shape == (64,)
            expected = before.mean(axis=1)
            expected[3] = 0.0
            np.testing.assert_allclose(mono, expected, atol=1e-6)
            np.testing.assert_array_equal(driver, before)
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
                np.array([0.0, 0.0, 0.0, 1.0, -1.0, 0.25], dtype=np.float32),
            )
        except Exception:
            raise
        finally:
            pass

    def test_pcm_read_and_write_use_one_pair_of_scales(self) -> None:
        """Reading and writing use one scale, so PCM samples pass through bit-exact."""
        try:
            floats = np.array([-2.0, -1.0, 0.0, 0.5, 1.0], dtype=np.float32)
            pcm16 = AudioFormatAdapter.s_Float32ToPcm(floats, InputSampleType.INT16)
            assert pcm16.dtype == np.int16
            assert pcm16.tolist() == [-32768, -32768, 0, 16384, 32767]
            pcm24 = AudioFormatAdapter.s_Float32ToPcm(floats, InputSampleType.INT24)
            assert pcm24.tolist() == [-8388608, -8388608, 0, 4194304, 8388607]
            back = AudioFormatAdapter.s_PcmToFloat32(np.array([-32768, 16384], dtype=np.int16))
            assert back.tolist() == [-1.0, 0.5]
            wide = AudioFormatAdapter.s_PcmToFloat32(np.array([-(2**31), 2**30], dtype=np.int32))
            assert wide.tolist() == [-1.0, 0.5]
            bytes8 = AudioFormatAdapter.s_PcmToFloat32(np.array([0, 128, 192], dtype=np.uint8))
            assert bytes8.tolist() == [-1.0, 0.0, 0.5]
            every = np.arange(-32768, 32768, dtype=np.int16)
            again = AudioFormatAdapter.s_Float32ToPcm(
                AudioFormatAdapter.s_PcmToFloat32(every), InputSampleType.INT16
            )
            np.testing.assert_array_equal(again, every)
            with pytest.raises(ValueError):
                AudioFormatAdapter.s_PcmToFloat32(np.zeros(2, dtype=np.int64))
            with pytest.raises(ValueError):
                AudioFormatAdapter.s_Float32ToPcm(floats, InputSampleType.FLOAT32)
        except Exception:
            raise
        finally:
            pass
