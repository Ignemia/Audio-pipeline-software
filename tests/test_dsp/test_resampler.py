"""Unit tests for AudioFormatAdapter and polyphase FIR StreamingResampler."""

import math

import numpy as np

from src.dsp_math import AudioFormatAdapter, InputSampleType, StreamingResampler


class TestAudioFormatAdapter:
    """Verifies int16, int24, stereo downmix, and NaN/Inf sanitization."""

    def test_int16_and_stereo_downmix(self) -> None:
        stereo_i16 = np.array([[16384, 0], [-32768, -32768]], dtype=np.int16)
        mono = AudioFormatAdapter.s_ToFloat32Mono(stereo_i16, InputSampleType.INT16)
        assert mono.dtype == np.float32
        assert mono.shape == (2,)
        np.testing.assert_allclose(mono, np.array([0.25, -1.0], dtype=np.float32), atol=1e-4)

    def test_int24_little_endian_decoding(self) -> None:
        # +4194304 (+0.5) = 0x400000 -> b"\x00\x00\x40", -8388608 (-1.0) = 0x800000 ->
        # b"\x00\x00\x80"
        raw = b"\x00\x00\x40\x00\x00\x80"
        decoded = AudioFormatAdapter.s_Int24BytesToFloat32(raw)
        assert decoded.dtype == np.float32
        np.testing.assert_allclose(decoded, np.array([0.5, -1.0], dtype=np.float32), atol=1e-5)

    def test_nan_inf_and_clipping_sanitization(self) -> None:
        dirty = np.array([np.nan, np.inf, -np.inf, 2.5, -3.0, 0.25], dtype=np.float32)
        clean = AudioFormatAdapter.s_SanitizeNonFinite(dirty)
        assert np.all(np.isfinite(clean))
        np.testing.assert_array_equal(
            clean,
            np.array([0.0, 1.0, -1.0, 1.0, -1.0, 0.25], dtype=np.float32),
        )


class TestStreamingResampler:
    """Verifies identity bypass, rational polyphase resampling accuracy, and chunk seam continuity.
    """

    def test_identity_48k_to_48k_is_passthrough(self) -> None:
        rs = StreamingResampler(src_rate=48000, dst_rate=48000)
        assert rs.m_is_identity() is True
        assert rs.m_get_ratio() == (1, 1)
        assert rs.m_get_group_delay_samples() == 0.0

        sig = np.linspace(-0.5, 0.5, 128, dtype=np.float32)
        out = rs.m_process(sig)
        np.testing.assert_array_equal(out, sig)

    def test_invalid_sample_rate_rejected(self) -> None:
        rs = StreamingResampler()
        res = rs.m_configure(src_rate=1000, dst_rate=48000)
        assert res.m_is_err()

    def test_16k_to_48k_streaming_sine_continuity(self) -> None:
        rs = StreamingResampler(src_rate=16000, dst_rate=48000)
        assert rs.m_is_identity() is False
        assert rs.m_get_ratio() == (3, 1)

        freq = 1000.0
        total_in = 1600  # 0.1 s at 16 kHz -> 4800 samples at 48 kHz
        t = np.arange(total_in, dtype=np.float64) / 16000.0
        sine_in = (0.5 * np.sin(2.0 * math.pi * freq * t)).astype(np.float32)

        chunks: list[np.ndarray] = []
        for idx in range(0, total_in, 128):
            chunks.append(rs.m_process(sine_in[idx : idx + 128]))
        out = np.concatenate(chunks)

        assert out.dtype == np.float32
        assert np.all(np.isfinite(out))
        assert out.shape[0] == total_in * 3

        # Steady-state region (skipping initial FIR transient) preserves 0.5 amplitude & 1 kHz
        # spectral peak
        steady = out[300:-300]
        assert abs(float(np.max(np.abs(steady))) - 0.5) < 0.03
        fft_freqs = np.fft.rfftfreq(steady.size, d=1.0 / 48000.0)
        peak_freq = float(fft_freqs[int(np.argmax(np.abs(np.fft.rfft(steady))))])
        assert abs(peak_freq - freq) < 25.0

    def test_44100_to_48000_dc_and_sine_seamless_chunks(self) -> None:
        rs = StreamingResampler(src_rate=44100, dst_rate=48000)
        assert rs.m_get_ratio() == (160, 147)

        # Unity DC check across chunks (validates per-phase branch normalization)
        dc_in = np.full(1024, 0.5, dtype=np.float32)
        dc_chunks = [rs.m_process(dc_in[i : i + 128]) for i in range(0, 1024, 128)]
        dc_out = np.concatenate(dc_chunks)
        np.testing.assert_allclose(dc_out[100:], 0.5, atol=1e-4)

        assert rs.m_reset() is True

        # 1 kHz sine across 128-sample chunks
        total_in = 4410  # 0.1 s -> ~4800 samples
        t = np.arange(total_in, dtype=np.float64) / 44100.0
        sine_in = (0.6 * np.sin(2.0 * math.pi * 1000.0 * t)).astype(np.float32)
        out = np.concatenate([rs.m_process(sine_in[i : i + 128]) for i in range(0, total_in, 128)])
        assert abs(out.shape[0] - 4800) <= 2

        steady = out[200:-200]
        # Verify zero boundary spikes (max sample-to-sample diff bounded by 1 kHz slope at 48 kHz)
        max_slope = 0.6 * (2.0 * math.pi * 1000.0 / 48000.0)
        assert float(np.max(np.abs(np.diff(steady)))) < max_slope * 1.15
