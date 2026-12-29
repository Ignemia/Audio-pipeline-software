"""Unit tests for polyphase FIR StreamingResampler."""

import math
import sys

import numpy as np
import pytest

from src.dsp_math import PolyphaseKernelDesigner, SampleSanitizer, StreamingResampler
from tests.support.allocation_meter import AllocationMeter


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

    @staticmethod
    def c_DownTone(src_rate: int, dst_rate: int, freq_hz: float) -> np.ndarray:
        """Resample one second of a 0.5 sine in uneven blocks."""
        try:
            resampler = StreamingResampler(src_rate=src_rate, dst_rate=dst_rate)
            turns = 2.0 * math.pi * freq_hz * np.arange(src_rate) / src_rate
            tone = (0.5 * np.sin(turns)).astype(np.float32)
            sizes = (1, 7, 480, 333, 1024)
            chunks: list[np.ndarray] = []
            position = 0
            while position < tone.shape[0]:
                size = sizes[len(chunks) % len(sizes)]
                chunks.append(resampler.m_process(tone[position : position + size]))
                position += size
            return np.concatenate(chunks).astype(np.float64)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("src_rate", "dst_rate", "freq_hz", "tolerance_db"),
        [
            (48000, 16000, 1000.0, 0.1),
            (48000, 16000, 6000.0, 1.0),
            (96000, 48000, 1000.0, 0.1),
            (96000, 48000, 18000.0, 0.1),
            (192000, 48000, 1000.0, 0.1),
            (192000, 48000, 9000.0, 0.1),
        ],
    )
    def test_downsampling_keeps_the_pass_band_clean(
        self, src_rate: int, dst_rate: int, freq_hz: float, tolerance_db: float
    ) -> None:
        """Below the new half rate the tone keeps its level and gains no other sound."""
        try:
            out = self.c_DownTone(src_rate, dst_rate, freq_hz)
            assert out.shape[0] == dst_rate
            steady = out[200:]
            level_db = 20.0 * math.log10(float(np.sqrt(2.0 * np.mean(steady**2))) / 0.5)
            assert abs(level_db) <= tolerance_db
            turns = 2.0 * math.pi * freq_hz * np.arange(steady.shape[0]) / dst_rate
            basis = np.stack([np.sin(turns), np.cos(turns)], axis=1)
            fit = basis @ np.linalg.lstsq(basis, steady, rcond=None)[0]
            noise = float(np.mean((steady - fit) ** 2))
            assert 10.0 * math.log10(float(np.mean(fit**2)) / max(noise, 1e-30)) > 80.0
        except Exception:
            raise
        finally:
            pass

    # The limits describe today's filter. Just above the new half rate it rejects little, so the
    # tones nearest to it have weak limits; a longer down-sampling filter can tighten them.
    @pytest.mark.parametrize(
        ("src_rate", "dst_rate", "freq_hz", "limit_db"),
        [
            (48000, 16000, 9000.0, -18.0),
            (48000, 16000, 12000.0, -55.0),
            (48000, 16000, 20000.0, -65.0),
            (96000, 48000, 27000.0, -30.0),
            (96000, 48000, 30000.0, -60.0),
            (96000, 48000, 36000.0, -60.0),
            (192000, 48000, 30000.0, -24.0),
            (192000, 48000, 36000.0, -55.0),
            (192000, 48000, 60000.0, -70.0),
        ],
    )
    def test_downsampling_rejects_what_would_fold_back(
        self, src_rate: int, dst_rate: int, freq_hz: float, limit_db: float
    ) -> None:
        """A tone above the new half rate comes out at most limit_db below its level."""
        try:
            steady = self.c_DownTone(src_rate, dst_rate, freq_hz)[dst_rate // 4 :]
            level_db = 20.0 * math.log10(float(np.sqrt(2.0 * np.mean(steady**2))) / 0.5 + 1e-12)
            assert level_db <= limit_db
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("rates", [(48000, 48000), (44100, 48000), (48000, 16000)])
    def test_the_shared_result_is_the_same_sound_without_new_arrays(
        self, rates: tuple[int, int]
    ) -> None:
        """The audio thread reads it before the next block; m_process hands out copies."""
        try:
            block = 4096
            copying, sharing = StreamingResampler(*rates), StreamingResampler(*rates)
            noise = np.random.default_rng(2).normal(0.0, 0.2, 3 * block).astype(np.float32)
            noise[[5, block]] = np.nan, np.inf
            for start in range(0, 3 * block, block):
                chunk = noise[start : start + block]
                np.testing.assert_array_equal(
                    sharing.m_process_shared(chunk), copying.m_process(chunk)
                )
            clean = noise[-block:]
            peak = AllocationMeter.s_PeakBytes(lambda: sharing.m_process_shared(clean), repeats=3)
            assert peak < block
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("rates", [(48000, 48000), (44100, 48000), (48000, 16000)])
    def test_peaks_above_full_scale_are_not_clipped(self, rates: tuple[int, int]) -> None:
        """A loud sound is the same sound at another level, at every rate."""
        try:
            times = np.arange(rates[0] // 10) / rates[0]
            quiet = (0.5 * np.sin(2.0 * np.pi * 440.0 * times)).astype(np.float32)
            expected = 4.0 * StreamingResampler(*rates).m_process(quiet)
            loud = StreamingResampler(*rates).m_process(4.0 * quiet)
            assert float(np.max(np.abs(loud))) > 1.99
            np.testing.assert_allclose(loud, expected, atol=1e-6)
        except Exception:
            raise
        finally:
            pass

    def test_cleaning_a_clean_block_makes_no_mask(self) -> None:
        """Every node cleans its input, so the usual block must cost no array."""
        try:
            source = np.full(8192, 0.25, dtype=np.float32)
            out = np.zeros(8192, dtype=np.float32)
            peak = AllocationMeter.s_PeakBytes(
                lambda: SampleSanitizer.s_SanitizeInto(source, out), repeats=3
            )
            assert peak < 4096
            np.testing.assert_array_equal(out, source)
            source[[0, 7, 8191]] = np.nan, np.inf, -np.inf
            assert SampleSanitizer.s_SanitizeInto(source, out) == 3
            assert out[[0, 7, 8191]].tolist() == [0.0, 0.0, 0.0] and out[1] == 0.25
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("rates", [(44100, 48000), (48000, 16000), (16000, 48000)])
    def test_a_block_is_filtered_without_a_step_per_sample(self, rates: tuple[int, int]) -> None:
        """XRT-05: a loop over the samples would hold the interpreter lock for the whole block."""
        calls: list[str] = []
        try:
            resampler = StreamingResampler(*rates)
            block = np.zeros(8192, dtype=np.float32)
            sys.setprofile(lambda _frame, event, _function: calls.append(event))
            out = resampler.m_process_shared(block)
            sys.setprofile(None)
            assert calls.count("c_call") < out.shape[0] / 20
        except Exception:
            raise
        finally:
            sys.setprofile(None)

    def test_the_block_filter_gives_the_samples_of_the_filter_formula(self) -> None:
        """XRT-05: exactly the samples of one dot product each, for any cut into blocks."""
        try:
            sound = np.random.default_rng(5).uniform(-0.5, 0.5, 6000).astype(np.float32)
            phases = PolyphaseKernelDesigner.s_RationalPhases(160, 147)
            taps = phases.shape[1]
            padded = np.concatenate([np.zeros(taps - 1, dtype=np.float32), sound])
            expected = []
            for number in range(math.ceil(sound.shape[0] * 160 / 147)):
                start, phase = divmod(number * 147, 160)
                expected.append(np.dot(padded[start : start + taps], phases[phase]))
            resampler = StreamingResampler(44100, 48000)
            cuts = [1, 2, 9, 521, 1545, 1546, 5000]
            parts = [resampler.m_process(part) for part in np.split(sound, cuts)]
            np.testing.assert_array_equal(
                np.concatenate(parts), np.array(expected, dtype=np.float32)
            )
        except Exception:
            raise
        finally:
            pass
