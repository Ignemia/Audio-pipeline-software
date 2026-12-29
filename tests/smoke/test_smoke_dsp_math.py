"""Smoke tests for dsp_math primitives on real vocal audio."""

import math

import numpy as np
import pytest

from src.dsp_math import (
    AudioHopFramer,
    BiquadDesigner,
    BiquadSosCascade,
    CascadedBoxSmoother,
    CircularDelayLine,
    DcBlockerFilter,
    DspPrimitiveConstants,
    DspUnitConverter,
    FftEngine,
    FilterKind,
    KWeightingLoudnessMeter,
    LevelMeter,
    OnePoleSmoother,
    ParameterSmoother,
    ScratchBuffer,
    SlidingWindowMin,
    StftFrameProcessor,
    StreamingResampler,
    SubWindowMinimum,
    TruePeakOversampler,
    WindowFactory,
)
from tests.smoke.smoke_constants import SmokeConstants
from tests.smoke.smoke_signals import SmokeSignals
from tests.smoke.utils import Smoke_Rms_Db
from tests.support import SampleAudio

pytestmark = pytest.mark.smoke


class TestSmokeDspMath:
    """dsp_math primitives on real audio."""

    def test_unit_level_and_smoothing(self) -> None:
        """Verify level meters, dB conversions, and smoothers on real audio."""
        try:
            clip = SmokeSignals.s_Vocal()
            assert (
                math.isfinite(LevelMeter.s_RmsDbfs(clip))
                and LevelMeter.s_Peak(clip) <= SmokeConstants.PEAK_LIMIT
            )
            assert (
                abs(DspUnitConverter.s_LinearToDb(DspUnitConverter.s_DbToLinear(-12.0)) - (-12.0))
                < 1e-9
            )
            assert 0.0 < OnePoleSmoother.s_Blend(0.0, 1.0, 0.9) < 1.0
            smoother = ParameterSmoother(1.0, SmokeConstants.RATE, SmokeConstants.SMOOTH_MS)
            smoother.m_set_target(0.5)
            ramp = np.ones(SmokeConstants.BLOCK, dtype=np.float32)
            assert (
                smoother.m_fill_ramp(ramp, SmokeConstants.BLOCK) is True
                and np.isfinite(ramp).all()
            )
        except Exception:
            raise
        finally:
            pass

    def test_filters_dc_and_delay(self) -> None:
        """Verify DC blocker, SOS biquad lowpass, and delay line on real audio."""
        try:
            clip = SmokeSignals.s_Vocal()
            dc_in = SampleAudio.s_WithDc(clip)
            out = np.zeros_like(dc_in)
            DcBlockerFilter(sample_rate=SmokeConstants.RATE).m_process_into(dc_in, out)
            assert abs(float(np.mean(out[SmokeConstants.RATE :]))) < abs(float(np.mean(dc_in)))
            cascade = BiquadSosCascade()
            wn = 4000.0 / (SmokeConstants.RATE / 2.0)
            cascade.m_set_sos(BiquadDesigner.s_ButterSos(FilterKind.LOWPASS, 4, wn))
            low = np.zeros_like(clip)
            cascade.m_process_into(clip, low)
            assert np.isfinite(low).all() and Smoke_Rms_Db(low) <= Smoke_Rms_Db(clip) + 0.1
            delay = CircularDelayLine(max_delay_samples=2048)
            dst = np.zeros(SmokeConstants.BLOCK, dtype=np.float32)
            for idx in range(0, SmokeConstants.BLOCK * 20, SmokeConstants.BLOCK):
                delay.m_write_and_read(clip[idx : idx + SmokeConstants.BLOCK], dst, 300)
            assert np.isfinite(dst).all()
        except Exception:
            raise
        finally:
            pass

    def test_stft_roundtrip_fft_window_resampler_framer(self) -> None:
        """Verify STFT roundtrip, FFT/window, streaming resampler, and hop framer."""
        try:
            clip = SmokeSignals.s_Vocal()
            stft = StftFrameProcessor()
            hop = DspPrimitiveConstants.DEFAULT_STFT_HOP
            recon = np.zeros(hop, dtype=np.float32)
            pieces: list[np.ndarray] = []
            for idx in range(0, hop * 200, hop):
                spec = stft.m_analyze_block(clip[idx : idx + hop])
                stft.m_synthesize_block(spec, recon)
                pieces.append(recon.copy())
            rebuilt = np.concatenate(pieces)
            delay = DspPrimitiveConstants.DEFAULT_STFT_SIZE - hop
            first = hop * SmokeConstants.STFT_SKIP_BLOCKS
            np.testing.assert_allclose(
                rebuilt[first:],
                clip[first - delay : rebuilt.shape[0] - delay],
                atol=SmokeConstants.STFT_TOL,
            )
            x = clip[:512]
            np.testing.assert_allclose(
                FftEngine.s_Irfft(FftEngine.s_Rfft(x, n=512), n=512), x, atol=1e-5
            )
            assert abs(float(WindowFactory.s_HannPeriodic(512)[0])) < 1e-12
            down = StreamingResampler(SmokeConstants.RATE, SmokeConstants.LOW_RATE)
            block = SmokeConstants.RESAMPLE_BLOCK
            low = np.concatenate(
                [down.m_process(clip[i : i + block]) for i in range(0, clip.shape[0], block)]
            )
            ratio = SmokeConstants.RATE // SmokeConstants.LOW_RATE
            low_block = block // ratio
            assert abs(low.shape[0] - clip.shape[0] // ratio) <= low_block
            assert np.isfinite(low).all()
            up = StreamingResampler(SmokeConstants.LOW_RATE, SmokeConstants.RATE)
            back = np.concatenate(
                [up.m_process(low[i : i + low_block]) for i in range(0, low.shape[0], low_block)]
            )
            assert abs(back.shape[0] - clip.shape[0]) <= block
            common = min(back.shape[0], clip.shape[0])
            level_change = Smoke_Rms_Db(back[SmokeConstants.RATE : common]) - Smoke_Rms_Db(
                clip[SmokeConstants.RATE : common]
            )
            assert abs(level_change) <= SmokeConstants.ROUNDTRIP_RMS_TOL_DB, level_change
            framer = AudioHopFramer(hop_size=SmokeConstants.STFT_HOP)
            framer.m_push_pair(clip[:512], clip[:512], 512)
            a = np.zeros(SmokeConstants.STFT_HOP, dtype=np.float32)
            b = np.zeros(SmokeConstants.STFT_HOP, dtype=np.float32)
            assert framer.m_has_hop() and framer.m_pop_hop_pair(a, b)
        except Exception:
            raise
        finally:
            pass

    def test_min_stats_and_scratch(self) -> None:
        """Verify sub-window minimum PSD tracker and scratch buffer growth."""
        try:
            clip = SmokeSignals.s_Vocal()
            tracker = SubWindowMinimum(257)
            spec = np.abs(FftEngine.s_Rfft(clip[:512], n=512)).astype(np.float32) ** 2
            tracker.m_prime(spec[:257])
            for idx in range(64):
                frame = clip[idx * 128 : idx * 128 + 512]
                tracker.m_update(
                    (np.abs(FftEngine.s_Rfft(frame, n=512)) ** 2).astype(np.float32)[:257], 8
                )
            assert np.all(np.isfinite(tracker.m_get_minimum())) and np.all(
                tracker.m_get_minimum() >= 0
            )
            arr = np.zeros(8, dtype=np.float32)
            assert ScratchBuffer.s_Ensure(arr, 16).shape[0] == 16
        except Exception:
            raise
        finally:
            pass

    def test_dynamics_primitives_on_vocal(self) -> None:
        """Verify TruePeakOversampler, SlidingWindowMin, BoxSmoother, and KWeighting meter."""
        try:
            clip = SmokeSignals.s_Vocal()
            tp = TruePeakOversampler()
            tp_peaks = np.zeros(SmokeConstants.BLOCK, dtype=np.float64)
            sw = SlidingWindowMin(window_len=73)
            min_out = np.zeros(SmokeConstants.BLOCK, dtype=np.float64)
            box = CascadedBoxSmoother(span_samples=72)
            box_out = np.zeros(SmokeConstants.BLOCK, dtype=np.float64)
            lufs = KWeightingLoudnessMeter(sample_rate=SmokeConstants.RATE)
            for idx in range(0, clip.shape[0], SmokeConstants.BLOCK):
                cnt = min(SmokeConstants.BLOCK, clip.shape[0] - idx)
                blk = clip[idx : idx + cnt]
                assert math.isfinite(tp.m_detect_peaks_into(blk, tp_peaks[:cnt], cnt))
                assert sw.m_process_block_into(tp_peaks[:cnt], min_out[:cnt], cnt) == cnt
                assert box.m_process_block_into(min_out[:cnt], box_out[:cnt], cnt) == cnt
                assert math.isfinite(lufs.m_process_block(blk, cnt))
            assert np.isfinite(box_out).all()
            assert -120.0 <= lufs.m_get_momentary_lufs() <= 24.0
        except Exception:
            raise
        finally:
            pass
