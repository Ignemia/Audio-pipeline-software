"""Milliseconds to samples, the exact resampler delay, and the load of a worker."""

import numpy as np
import pytest

from src.dsp_math import DspUnitConverter, LateHopMonitor, StreamingResampler


class TestTimesAndLoad:
    """Small helpers that several filters share."""

    def test_ms_to_samples(self) -> None:
        """Rounded to the nearest sample, never negative."""
        try:
            assert DspUnitConverter.s_MsToSamples(10.0, 48000) == 480
            assert DspUnitConverter.s_MsToSamples(2.7, 44100) == 119
            assert DspUnitConverter.s_MsToSampleSpan(5.0, 44100) == 220.5
            assert DspUnitConverter.s_PowerToDbArray(np.array([0.01])).tolist() == [-20.0]
            assert DspUnitConverter.s_ExponentialDecay(np.zeros(1), 4.0).tolist() == [1.0]
            assert DspUnitConverter.s_MsToSamples(0.0, 48000) == 0
            assert DspUnitConverter.s_MsToSamples(-5.0, 48000) == 0
            with pytest.raises(RuntimeError):
                DspUnitConverter.s_MsToSamples(float("nan"), 48000)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("source", "target"), [(44100, 48000), (48000, 44100), (48000, 16000)])
    def test_group_delay_is_exact(self, source: int, target: int) -> None:
        """A slow sine comes out later by the reported delay, to a hundredth of a sample."""
        try:
            resampler = StreamingResampler()
            assert resampler.m_configure(source, target).m_is_ok()
            hertz = 200.0
            tone = np.sin(2.0 * np.pi * hertz * np.arange(source) / source).astype(np.float32)
            out = resampler.m_process(tone).astype(np.float64)[target // 10 :]
            turns = 2.0 * np.pi * hertz * (np.arange(out.size) + target // 10) / target
            phase = np.arctan2(-(out @ np.cos(turns)), out @ np.sin(turns))
            delay = phase / (2.0 * np.pi * hertz) * source
            assert delay == pytest.approx(resampler.m_get_group_delay_samples(), abs=0.02)
        except Exception:
            raise
        finally:
            pass

    def test_late_hop_monitor_forgets_old_hops(self) -> None:
        """Only the last window counts."""
        try:
            monitor = LateHopMonitor(4, 50.0)
            assert monitor.m_get_late_ratio() == 0.0 and monitor.m_get_busy_ms() == 0.0
            for spent, late in ((9.0, True), (1.0, False), (2.0, True), (3.0, False), (4.0, False)):
                monitor.m_record(spent, late)
            assert monitor.m_get_late_ratio() == 0.25
            assert monitor.m_get_busy_ms() == 2.5
            assert 3.9 < monitor.m_get_p99_ms() <= 4.0
            assert monitor.m_reset() and monitor.m_get_p99_ms() == 0.0
        except Exception:
            raise
        finally:
            pass
