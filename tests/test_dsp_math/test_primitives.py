"""Unit tests for shared real-time DSP primitives."""

import math

import numpy as np
import pytest
from scipy import signal

from src.dsp_core import StatusCode
from src.dsp_math import (
    AudioHopFramer,
    BiquadSosCascade,
    CircularDelayLine,
    DcBlockerFilter,
    DspUnitConverter,
    DspValueValidator,
    FadeCurve,
    OnePoleRmsFollower,
    OnePoleSmoother,
    ParameterSmoother,
    SampleSanitizer,
    StftFrameProcessor,
)


class TestDspPrimitives:
    """Verifies unit conversion, validation, smoothing, delay, DC blocker, STFT, and SOS."""

    def test_unit_converter_and_sanitize(self) -> None:
        """Verify dB/linear conversions, time constant calc, and non-finite scrubbing."""
        try:
            assert abs(DspUnitConverter.s_DbToLinear(6.0206) - 2.0) < 1e-4
            assert abs(DspUnitConverter.s_DbToLinear(-6.0206) - 0.5) < 1e-4
            assert abs(DspUnitConverter.s_LinearToDb(0.5) - (-6.0206)) < 1e-3
            assert DspUnitConverter.s_LinearToDb(0.0, floor_db=-120.0) == -120.0
            assert DspUnitConverter.s_TimeMsToCoeff(0.0, 48000) == 0.0
            assert 0.0 < DspUnitConverter.s_TimeMsToCoeff(5.0, 48000) < 1.0
            assert DspUnitConverter.s_MsToHops(8.0, 48000, 128) == 3.0
            assert DspUnitConverter.s_MsToHops(8.0, 0, 128) == 0.0
            # After RT60 the reverberation is down by 60 dB: 1/1000 in amplitude, 1e-6 in power.
            per_hop = DspUnitConverter.s_Rt60ToCoeff(400.0, 128, 48000)
            assert math.isclose(per_hop ** (0.4 * 48000 / 128), 1e-3, rel_tol=1e-9)
            power_per_hop = DspUnitConverter.s_Rt60ToPowerCoeff(400.0, 128, 48000)
            assert math.isclose(power_per_hop ** (0.4 * 48000 / 128), 1e-6, rel_tol=1e-9)

            src = np.array(
                [0.25, float("nan"), float("inf"), -float("inf"), -0.5], dtype=np.float32
            )
            dst = np.zeros_like(src)
            scrubbed = SampleSanitizer.s_SanitizeInto(src, dst)
            assert scrubbed == 3
            np.testing.assert_allclose(dst, np.array([0.25, 0.0, 0.0, 0.0, -0.5], dtype=np.float32))
        except Exception:
            raise
        finally:
            pass

    def test_value_validator_rejects_bool_nan_inf_and_bad_choices(self) -> None:
        """Verify strict validator rejects bools, non-finite floats, and unknown choices."""
        try:
            assert (
                DspValueValidator.s_ParseFiniteFloat(True, -10.0, 10.0).m_get_code()
                == StatusCode.INVALID_PARAMETER
            )
            assert DspValueValidator.s_ParseFiniteFloat(float("nan"), -10.0, 10.0).m_is_err()
            huge = DspValueValidator.s_ParseFiniteFloat(10**400, -10.0, 10.0)
            assert huge.m_get_code() == StatusCode.INVALID_PARAMETER
            assert DspValueValidator.s_ParseFiniteFloat(float("inf"), -10.0, 10.0).m_is_err()
            assert DspValueValidator.s_ParseFiniteFloat(12.0, -10.0, 10.0).m_is_err()
            ok = DspValueValidator.s_ParseFiniteFloat(-3.5, -10.0, 10.0)
            assert ok.m_is_ok() and ok.m_get_data() == -3.5

            assert DspValueValidator.s_ParseBool("yes").m_is_err()
            assert DspValueValidator.s_ParseBool(1).m_is_err()
            assert DspValueValidator.s_ParseBool(False).m_get_data() is False

            assert (
                DspValueValidator.s_ParseStrChoice("fast", ("fast", "smooth")).m_get_data()
                == "fast"
            )
            assert DspValueValidator.s_ParseStrChoice("turbo", ("fast", "smooth")).m_is_err()
            parsed = DspValueValidator.s_ParseEnum(" raised_cosine ", FadeCurve)
            assert parsed.m_get_data() is FadeCurve.RAISED_COSINE
            assert DspValueValidator.s_ParseEnum("turbo", FadeCurve).m_is_err()
            assert DspValueValidator.s_ParseEnum(3, FadeCurve).m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_parameter_smoother_zipper_free_ramp_and_instant_mode(self) -> None:
        """Verify smooth parameter ramping and instant zero-ms jump behavior."""
        try:
            smoother = ParameterSmoother(initial_value=1.0, sample_rate=48000, smooth_ms=5.0)
            smoother.m_set_target(2.0)
            out = np.zeros(128, dtype=np.float32)
            assert smoother.m_fill_ramp(out, 128) is True
            diffs = np.diff(out)
            assert np.all(diffs >= 0.0)
            assert float(np.max(diffs)) < 0.01
            assert 1.3 < float(out[-1]) < 2.0

            smoother.m_configure(48000, 0.0)
            smoother.m_set_target(0.25)
            assert smoother.m_fill_ramp(out, 128) is True
            np.testing.assert_allclose(out, 0.25, atol=1e-6)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("delay", [0, 1, 200])
    def test_circular_delay_line_alignment_across_wraparound(self, delay: int) -> None:
        """A ramp stays sample-exact while the ring wraps and while it grows."""
        try:
            delay_line = CircularDelayLine(max_delay_samples=200)
            assert delay_line.m_configure(max_delay_samples=200, block_samples=64)
            # Uneven blocks over several ring lengths (264), two of them above the reserve.
            sizes = [64, 1, 63, 40, 64, 64, 17, 64, 64, 64, 300, 64, 5, 64, 500, 64, 64, 64]
            ramp = np.arange(1, sum(sizes) + 1, dtype=np.float32)
            chunks: list[np.ndarray] = []
            start = 0
            for size in sizes:
                out = np.zeros(size, dtype=np.float32)
                assert delay_line.m_write_and_read(ramp[start : start + size], out, delay) == size
                chunks.append(out)
                start += size
            expected = np.concatenate([np.zeros(delay, dtype=np.float32), ramp])[: ramp.shape[0]]
            np.testing.assert_array_equal(np.concatenate(chunks), expected)
        except Exception:
            raise
        finally:
            pass

    def test_dc_blocker_removes_dc_and_preserves_1khz_sine(self) -> None:
        """Verify DC blocker removes offset while passing 1 kHz audio cleanly."""
        try:
            dc_blocker = DcBlockerFilter(sample_rate=48000, cutoff_hz=5.0)
            t = np.arange(24000, dtype=np.float32) / 48000.0
            tone = (0.4 + 0.25 * np.sin(2.0 * math.pi * 1000.0 * t)).astype(np.float32)
            out = np.zeros(128, dtype=np.float32)
            tail_blocks: list[np.ndarray] = []
            for idx in range(0, len(tone), 128):
                blk = tone[idx : idx + 128]
                dc_blocker.m_process_into(blk, out[: len(blk)])
                if idx >= 18000:
                    tail_blocks.append(out[: len(blk)].copy())
            tail = np.concatenate(tail_blocks)
            assert abs(float(np.mean(tail))) < 0.003
            assert abs(float(np.max(np.abs(tail))) - 0.25) < 0.01
        except Exception:
            raise
        finally:
            pass

    def test_stft_frame_processor_unity_cola_reconstruction(self) -> None:
        """Verify perfect STFT OLA reconstruction after 384-sample latency."""
        try:
            stft = StftFrameProcessor(fft_size=512, hop_size=128)
            t = np.arange(4096, dtype=np.float32) / 48000.0
            sig = (
                0.35 * np.sin(2.0 * math.pi * 330.0 * t) + 0.2 * np.cos(2.0 * math.pi * 1240.0 * t)
            ).astype(np.float32)
            recon = np.zeros_like(sig)
            hop_out = np.zeros(128, dtype=np.float32)
            for pos in range(0, len(sig), 128):
                spec = stft.m_analyze_block(sig[pos : pos + 128])
                stft.m_synthesize_block(spec, hop_out)
                recon[pos : pos + 128] = hop_out
            delay = 512 - 128
            np.testing.assert_allclose(
                recon[1024:], sig[1024 - delay : len(sig) - delay], atol=1e-4
            )
        except Exception:
            raise
        finally:
            pass

    def test_biquad_sos_cascade_attenuates_dc(self) -> None:
        """Verify high-pass SOS biquad cascade attenuates constant DC signal."""
        try:
            sos_hp = np.asarray(
                signal.butter(2, 200.0 / 24000.0, btype="highpass", output="sos"),
                dtype=np.float64,
            )
            biquad = BiquadSosCascade()
            assert biquad.m_set_sos(sos_hp) is True
            buf = np.full(256, 0.5, dtype=np.float32)
            out = np.zeros_like(buf)
            for _ in range(10):
                biquad.m_process_into(buf, out)
            assert abs(float(out[-1])) < 0.01
        except Exception:
            raise
        finally:
            pass

    def test_a_target_too_short_is_an_error_not_old_samples(self) -> None:
        """Sanitizing and ramping raise instead of leaving the last block in the target."""
        try:
            source = np.ones(8, dtype=np.float32)
            short = np.zeros(4, dtype=np.float32)
            with pytest.raises(RuntimeError):
                SampleSanitizer.s_SanitizeInto(source, short)
            smoother = ParameterSmoother(1.0, 48000, 5.0)
            with pytest.raises(RuntimeError):
                smoother.m_fill_ramp(short, 8)
            assert smoother.m_set_target(0.0)
            with pytest.raises(RuntimeError):
                smoother.m_fill_ramp(short, 8)
            assert smoother.m_fill_ramp(short, 0) is True
        except Exception:
            raise
        finally:
            pass

    def test_clamp_keeps_the_type_and_the_limits(self) -> None:
        """Values outside the limits land on them; whole numbers stay whole."""
        try:
            assert DspUnitConverter.s_Clamp(5, 1, 3) == 3
            assert isinstance(DspUnitConverter.s_Clamp(5, 1, 3), int)
            assert DspUnitConverter.s_Clamp(-2.0, -1.0, 1.0) == -1.0
            assert DspUnitConverter.s_Clamp(0.5, -1.0, 1.0) == 0.5
        except Exception:
            raise
        finally:
            pass

    def test_rms_follower_carries_its_power_across_blocks(self) -> None:
        """Two halves give the power of one block; a reset starts silent again."""
        try:
            samples = (0.5 * np.sin(np.arange(512) * 0.1)).astype(np.float32)
            whole, halves = OnePoleRmsFollower(16), OnePoleRmsFollower(16)
            assert whole.m_configure(15.0, 48000) and halves.m_configure(15.0, 48000)
            expected = whole.m_follow(samples)
            first, second = halves.m_follow(samples[:256]), halves.m_follow(samples[256:])
            np.testing.assert_array_equal(np.concatenate([first, second]), expected)
            assert halves.m_reset()
            np.testing.assert_array_equal(halves.m_follow(samples), expected)
        except Exception:
            raise
        finally:
            pass

    def test_rms_follower_reaches_63_percent_after_its_window(self) -> None:
        """After a step to a constant 0.5 the power is 1 - 1/e of 0.25 at window_ms."""
        try:
            follower = OnePoleRmsFollower(14400)
            assert follower.m_configure(15.0, 48000)
            power = follower.m_follow(np.full(14400, 0.5, dtype=np.float32))
            assert power[719] == pytest.approx(0.25 * (1.0 - math.exp(-1.0)), rel=1e-6)
            assert power[-1] == pytest.approx(0.25, rel=1e-6)
        except Exception:
            raise
        finally:
            pass

    def test_one_pole_blend_picks_alpha_by_direction(self) -> None:
        """A rising value uses one coefficient, a falling one the other; ties are chosen."""
        try:
            assert OnePoleSmoother.s_BlendRiseFall(1.0, 2.0, 0.75, 0.5) == 1.25
            assert OnePoleSmoother.s_BlendRiseFall(1.0, 0.0, 0.75, 0.5) == 0.5
            previous = np.array([1.0, 1.0], dtype=np.float32)
            blended = OnePoleSmoother.s_BlendRiseFall(
                previous,
                np.array([2.0, 0.0], dtype=np.float32),
                np.float32(0.75),
                np.float32(0.5),
            )
            assert blended.dtype == np.float32
            np.testing.assert_array_equal(blended, [1.25, 0.5])
        except Exception:
            raise
        finally:
            pass

    def test_audio_hop_framer_seamless_arbitrary_blocks(self) -> None:
        """Verify AudioHopFramer re-frames arbitrary block lengths without glitches."""
        try:
            hop = 128
            framer = AudioHopFramer(hop_size=hop)
            t = np.arange(6400, dtype=np.float32) / 48000.0
            sig_a = (0.3 * np.sin(2.0 * math.pi * 440.0 * t)).astype(np.float32)
            sig_b = (-0.2 * np.cos(2.0 * math.pi * 220.0 * t)).astype(np.float32)

            hop_a = np.zeros(hop, dtype=np.float32)
            hop_b = np.zeros(hop, dtype=np.float32)
            out_chunks: list[np.ndarray] = []
            pattern = (64, 139, 140, 256, 128)
            pos = 0
            step_idx = 0
            while pos < len(sig_a):
                blk_len = min(pattern[step_idx % len(pattern)], len(sig_a) - pos)
                step_idx += 1
                framer.m_push_pair(sig_a[pos : pos + blk_len], sig_b[pos : pos + blk_len], blk_len)
                while framer.m_has_hop():
                    assert framer.m_pop_hop_pair(hop_a, hop_b) is True
                    mixed = (hop_a + hop_b).astype(np.float32)
                    framer.m_push_output_hop(mixed)
                out_blk = np.zeros(blk_len, dtype=np.float32)
                framer.m_pop_output(out_blk, blk_len)
                out_chunks.append(out_blk)
                pos += blk_len

            joined = np.concatenate(out_chunks)
            expected = sig_a + sig_b
            np.testing.assert_allclose(joined[hop:], expected[: len(joined) - hop], atol=1e-6)
        except Exception:
            raise
        finally:
            pass
