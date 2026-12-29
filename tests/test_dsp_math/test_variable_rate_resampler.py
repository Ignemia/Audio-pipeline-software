"""Unit tests for Smith & Gossett (1984) VariableRateResampler SNR, phase continuity, and safety."""

import math

import numpy as np
import pytest

from src.dsp_math import ClockDriftConstants, VariableRateResampler
from tests.support.allocation_meter import AllocationMeter


class TestVariableRateResampler:
    """Verifies multi-tone SNR, cross-rate synthesis, chunk continuity, and NaN/Inf scrubbing."""

    GROUP_DELAY: float = ClockDriftConstants.TAPS / 2.0 - 1.0  # in source samples

    def test_high_snr_across_voice_and_upper_band_at_drifted_rate(self) -> None:
        """Verify >80 dB SNR across 1k-12k tones under +150 ppm drift."""
        try:
            sr = 48000
            ratio_corr = 1.00015
            resamp = VariableRateResampler(src_rate=sr, dst_rate=sr)
            n_src = 48000
            t_src = np.arange(n_src, dtype=np.float64) / float(sr)
            out_len = 20000
            out_blk = 278

            for freq_hz in (1000.0, 4000.0, 8000.0, 12000.0):
                resamp.m_reset()
                src_sig = np.sin(2.0 * math.pi * freq_hz * t_src).astype(np.float32)
                phase0 = self.GROUP_DELAY
                chunks: list[np.ndarray] = []
                src_ptr = 0
                out_dst = np.zeros(out_blk, dtype=np.float32)
                while sum(c.shape[0] for c in chunks) < out_len:
                    need = resamp.m_needed_source_samples(out_blk, ratio_corr)
                    piece = src_sig[src_ptr : src_ptr + need]
                    src_ptr += need
                    resamp.m_synthesize_into(piece, out_dst, out_blk, ratio_corr)
                    chunks.append(out_dst.copy())

                rendered = np.concatenate(chunks)[:out_len].astype(np.float64)
                idx_out = np.arange(500, out_len, dtype=np.float64)
                src_coords = (phase0 + idx_out * ratio_corr) - 16.0
                expected = np.sin(2.0 * math.pi * freq_hz * (src_coords / float(sr)))
                err = rendered[500:] - expected
                snr_db = 10.0 * math.log10(
                    float(np.mean(expected**2)) / max(1e-18, float(np.mean(err**2)))
                )
                assert snr_db > 80.0, f"SNR at {freq_hz} Hz was only {snr_db:.2f} dB"
        except Exception:
            raise
        finally:
            pass

    def test_cross_rate_44100_to_48000_preserves_tone_cleanly(self) -> None:
        """Verify 44.1k->48k cross-rate resampling preserves 1 kHz tone with >78 dB SNR."""
        try:
            src_sr = 44100
            dst_sr = 48000
            resamp = VariableRateResampler(src_rate=src_sr, dst_rate=dst_sr)
            t_src = np.arange(44100, dtype=np.float64) / float(src_sr)
            src_sig = np.sin(2.0 * math.pi * 1000.0 * t_src).astype(np.float32)

            chunks: list[np.ndarray] = []
            src_ptr = 0
            out_blk = 256
            out_dst = np.zeros(out_blk, dtype=np.float32)
            for _ in range(50):
                need = resamp.m_needed_source_samples(out_blk, 1.0)
                resamp.m_synthesize_into(src_sig[src_ptr : src_ptr + need], out_dst, out_blk, 1.0)
                src_ptr += need
                chunks.append(out_dst.copy())

            rendered = np.concatenate(chunks).astype(np.float64)
            idx_out = np.arange(500, rendered.shape[0], dtype=np.float64)
            step = float(src_sr) / float(dst_sr)
            src_coords = (self.GROUP_DELAY + idx_out * step) - 16.0
            expected = np.sin(2.0 * math.pi * 1000.0 * (src_coords / float(src_sr)))
            err = rendered[500:] - expected
            snr_db = 10.0 * math.log10(
                float(np.mean(expected**2)) / max(1e-18, float(np.mean(err**2)))
            )
            assert snr_db > 78.0
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("src_rate", "block"),
        [(48000, 2048), (48000, 4096), (96000, 1024), (192000, 8192), (48000, 20000)],
    )
    def test_a_large_block_keeps_the_filter_history(self, src_rate: int, block: int) -> None:
        """Two large blocks give the same sound as many small ones, also where the buffer grows."""
        try:
            turns = 2.0 * math.pi * 1000.0 * np.arange(9 * block) / src_rate
            tone = (0.5 * np.sin(turns)).astype(np.float32)
            rendered = []
            for size in (block, block // 8):
                resampler = VariableRateResampler(src_rate=src_rate, dst_rate=48000)
                out = np.zeros(2 * block, dtype=np.float32)
                position = 0
                for start in range(0, 2 * block, size):
                    need = resampler.m_needed_source_samples(size)
                    chunk = tone[position : position + need]
                    assert resampler.m_synthesize_into(chunk, out[start : start + size], size)
                    position += need
                rendered.append(out)
            np.testing.assert_allclose(rendered[0], rendered[1], atol=1e-5)
        except Exception:
            raise
        finally:
            pass

    def test_a_block_makes_no_new_arrays(self) -> None:
        """The output callback and the echo reference run this on the audio thread."""
        try:
            block = 8192
            resampler = VariableRateResampler(src_rate=48000, dst_rate=48000)
            source = np.full(2 * block, 0.25, dtype=np.float32)
            out = np.zeros(block, dtype=np.float32)

            def render() -> int:
                """Render one block of a drifting clock."""
                need = resampler.m_needed_source_samples(block, 1.001)
                return resampler.m_synthesize_into(source[:need], out, block, 1.001)

            assert AllocationMeter.s_PeakBytes(render, repeats=3) < block // 2
        except Exception:
            raise
        finally:
            pass

    def test_unity_passthrough_and_non_finite_scrubbing(self) -> None:
        """Verify unity passthrough scrubs non-finite inputs and bad sample rates error."""
        try:
            resamp = VariableRateResampler(src_rate=48000, dst_rate=48000)
            assert resamp.m_is_unity_passthrough_ready(1.0) is True
            src = np.array([0.25, float("nan"), -0.5, float("inf")] * 32, dtype=np.float32)
            dst = np.zeros(128, dtype=np.float32)
            written = resamp.m_passthrough_into(src, dst, 128)
            assert written == 128
            assert bool(np.all(np.isfinite(dst)))
            assert float(dst[0]) == 0.25
            assert float(dst[1]) == 0.0
            assert float(dst[2]) == -0.5

            err_res = resamp.m_configure(src_rate=1000, dst_rate=48000)
            assert err_res.m_is_err() is True
        except Exception:
            raise
        finally:
            pass

    # Pass tones and fold-back limits of today's 16-tap filter going down; a longer
    # down-sampling filter can tighten them.
    @pytest.mark.parametrize(
        ("src_rate", "freq_hz", "lowest_db", "highest_db"),
        [
            (96000, 1000.0, -0.1, 0.1),
            (96000, 9000.0, -0.2, 0.1),
            (96000, 30000.0, -200.0, -23.0),
            (96000, 36000.0, -200.0, -50.0),
            (192000, 1000.0, -0.1, 0.1),
            (192000, 9000.0, -1.0, 0.1),
            (192000, 36000.0, -200.0, -19.0),
            (192000, 60000.0, -200.0, -80.0),
        ],
    )
    def test_downsampling_to_48k_keeps_voice_and_rejects_fold_back(
        self, src_rate: int, freq_hz: float, lowest_db: float, highest_db: float
    ) -> None:
        """Voice tones keep their level; tones above 24 kHz are attenuated."""
        try:
            resampler = VariableRateResampler(src_rate=src_rate, dst_rate=48000)
            turns = 2.0 * math.pi * freq_hz * np.arange(src_rate) / src_rate
            tone = (0.5 * np.sin(turns)).astype(np.float32)
            out = np.zeros(256, dtype=np.float32)
            chunks: list[np.ndarray] = []
            position = 0
            while position + resampler.m_needed_source_samples(256) <= tone.shape[0]:
                need = resampler.m_needed_source_samples(256)
                made = resampler.m_synthesize_into(tone[position : position + need], out, 256)
                assert made == 256
                chunks.append(out.copy())
                position += need
            steady = np.concatenate(chunks)[12000:].astype(np.float64)
            level_db = 20.0 * math.log10(float(np.sqrt(2.0 * np.mean(steady**2))) / 0.5 + 1e-12)
            assert lowest_db <= level_db <= highest_db
        except Exception:
            raise
        finally:
            pass

    # Passband tones must stay clean; tones above the new Nyquist are attenuated as far as
    # today's 16-tap filter does it.
    @pytest.mark.parametrize(
        ("dst_rate", "freq_hz", "lowest_db", "highest_db", "least_snr_db"),
        [
            (44100, 1000.0, -0.1, 0.1, 85.0),
            (44100, 16000.0, -1.0, 0.1, 80.0),
            (44100, 23500.0, -200.0, -18.0, None),
            (16000, 1000.0, -0.1, 0.1, 90.0),
            (16000, 3000.0, -0.7, 0.1, 90.0),
            (16000, 12000.0, -200.0, -25.0, None),
            (16000, 16000.0, -200.0, -70.0, None),
        ],
    )
    def test_downsampling_from_48k_keeps_the_passband_clean(
        self,
        dst_rate: int,
        freq_hz: float,
        lowest_db: float,
        highest_db: float,
        least_snr_db: float | None,
    ) -> None:
        """The cutoff follows the lower output rate."""
        try:
            resampler = VariableRateResampler(src_rate=48000, dst_rate=dst_rate)
            turns = 2.0 * math.pi * freq_hz * np.arange(48000) / 48000
            tone = (0.5 * np.sin(turns)).astype(np.float32)
            out = np.zeros(256, dtype=np.float32)
            chunks: list[np.ndarray] = []
            position = 0
            while position + resampler.m_needed_source_samples(256) <= tone.shape[0]:
                need = resampler.m_needed_source_samples(256)
                assert resampler.m_synthesize_into(tone[position : position + need], out, 256)
                chunks.append(out.copy())
                position += need
            steady = np.concatenate(chunks)[2000:].astype(np.float64)
            level_db = 20.0 * math.log10(float(np.sqrt(2.0 * np.mean(steady**2))) / 0.5 + 1e-12)
            assert lowest_db <= level_db <= highest_db
            if least_snr_db is None:
                return
            phases = 2.0 * math.pi * freq_hz * np.arange(steady.shape[0]) / dst_rate
            basis = np.stack([np.sin(phases), np.cos(phases)], axis=1)
            fitted = basis @ np.linalg.lstsq(basis, steady, rcond=None)[0]
            noise_power = max(1e-20, float(np.mean((steady - fitted) ** 2)))
            assert 10.0 * math.log10(float(np.mean(fitted**2)) / noise_power) > least_snr_db
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("src_rate", "dst_rate"), [(384000, 48000), (48000, 384000), (0, 48000)]
    )
    def test_unsupported_rate_is_refused_at_construction(
        self, src_rate: int, dst_rate: int
    ) -> None:
        """A rate outside the supported range raises instead of leaving a table of ones."""
        try:
            with pytest.raises(RuntimeError):
                VariableRateResampler(src_rate=src_rate, dst_rate=dst_rate)
        except Exception:
            raise
        finally:
            pass
