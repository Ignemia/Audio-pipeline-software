"""Unit tests for polyphase FIR StreamingResampler."""

import math

import numpy as np

from src.dsp_math import StreamingResampler


class TestStreamingResampler:
    """Verifies identity bypass, rational polyphase resampling accuracy, and seam continuity."""

    def test_identity_48k_to_48k_is_passthrough(self) -> None:
        """Verify matched sample rates enable zero-delay identity passthrough."""
        try:
            resampler = StreamingResampler(src_rate=48000, dst_rate=48000)
            assert resampler.m_is_identity() is True
            assert resampler.m_get_ratio() == (1, 1)
            assert resampler.m_get_group_delay_samples() == 0.0

            sig = np.linspace(-0.5, 0.5, 128, dtype=np.float32)
            out = resampler.m_process(sig)
            np.testing.assert_array_equal(out, sig)
        except Exception:
            raise
        finally:
            pass

    def test_invalid_sample_rate_rejected(self) -> None:
        """Verify out-of-range source rates return an error result."""
        try:
            resampler = StreamingResampler()
            res = resampler.m_configure(src_rate=1000, dst_rate=48000)
            assert res.m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_16k_to_48k_streaming_sine_continuity(self) -> None:
        """Verify 3x rational upsampling preserves amplitude and 1 kHz peak frequency."""
        try:
            resampler = StreamingResampler(src_rate=16000, dst_rate=48000)
            assert resampler.m_is_identity() is False
            assert resampler.m_get_ratio() == (3, 1)

            freq = 1000.0
            total_in = 1600
            t = np.arange(total_in, dtype=np.float64) / 16000.0
            sine_in = (0.5 * np.sin(2.0 * math.pi * freq * t)).astype(np.float32)

            chunks: list[np.ndarray] = []
            for idx in range(0, total_in, 128):
                chunks.append(resampler.m_process(sine_in[idx : idx + 128]))
            out = np.concatenate(chunks)

            assert out.dtype == np.float32
            assert np.all(np.isfinite(out))
            assert out.shape[0] == total_in * 3

            steady = out[300:-300]
            assert abs(float(np.max(np.abs(steady))) - 0.5) < 0.03
            fft_freqs = np.fft.rfftfreq(steady.size, d=1.0 / 48000.0)
            peak_freq = float(fft_freqs[int(np.argmax(np.abs(np.fft.rfft(steady))))])
            assert abs(peak_freq - freq) < 25.0
        except Exception:
            raise
        finally:
            pass

    def test_44100_to_48000_dc_and_sine_seamless_chunks(self) -> None:
        """Verify 44.1k->48k polyphase branch normalization preserves DC and slope continuity."""
        try:
            resampler = StreamingResampler(src_rate=44100, dst_rate=48000)
            assert resampler.m_get_ratio() == (160, 147)

            dc_in = np.full(1024, 0.5, dtype=np.float32)
            dc_chunks = [resampler.m_process(dc_in[i : i + 128]) for i in range(0, 1024, 128)]
            dc_out = np.concatenate(dc_chunks)
            np.testing.assert_allclose(dc_out[100:], 0.5, atol=1e-4)

            assert resampler.m_reset() is True

            total_in = 4410
            t = np.arange(total_in, dtype=np.float64) / 44100.0
            sine_in = (0.6 * np.sin(2.0 * math.pi * 1000.0 * t)).astype(np.float32)
            out = np.concatenate(
                [resampler.m_process(sine_in[i : i + 128]) for i in range(0, total_in, 128)]
            )
            assert abs(out.shape[0] - 4800) <= 2

            steady = out[200:-200]
            max_slope = 0.6 * (2.0 * math.pi * 1000.0 / 48000.0)
            assert float(np.max(np.abs(np.diff(steady)))) < max_slope * 1.15
        except Exception:
            raise
        finally:
            pass
