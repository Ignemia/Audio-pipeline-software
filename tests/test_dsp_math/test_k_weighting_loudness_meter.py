"""Unit tests for ITU-R BS.1770-4 / BS.1770-5 KWeightingLoudnessMeter."""

import math

import numpy as np

from src.dsp_math import KWeightingLoudnessMeter


class TestKWeightingLoudnessMeter:
    """Multi-rate bilinear K-weighting calibration, 400 ms window, and stability guards."""

    CAL_FREQ_HZ: float = 997.0
    TARGET_LUFS_0DBFS_SINE: float = -3.0103
    TOLERANCE_LU: float = 0.05

    def test_calibration_997hz_0dbfs_sine_across_sample_rates(self) -> None:
        """Verify 997 Hz 0 dBFS sine measures -3.01 LUFS at 44.1k, 48k, and 96k Hz."""
        try:
            for sr in (44100, 48000, 96000):
                meter = KWeightingLoudnessMeter(sample_rate=sr)
                n = round(1.2 * sr)
                t = np.arange(n, dtype=np.float64) / float(sr)
                sine = np.sin(2.0 * math.pi * self.CAL_FREQ_HZ * t).astype(np.float32)
                for pos in range(0, n, 256):
                    cnt = min(256, n - pos)
                    meter.m_process_block(sine[pos : pos + cnt], cnt)
                lufs = meter.m_get_momentary_lufs()
                assert abs(lufs - self.TARGET_LUFS_0DBFS_SINE) <= self.TOLERANCE_LU
        except Exception:
            raise
        finally:
            pass

    def test_silence_reset_and_invalid_sample_rate_rejected(self) -> None:
        """Verify silence floor reset and invalid sample rate rejection."""
        try:
            meter = KWeightingLoudnessMeter(sample_rate=48000)
            loud = np.full(1024, 0.5, dtype=np.float32)
            val = meter.m_process_block(loud, 1024)
            assert math.isfinite(val) and val > -40.0
            assert meter.m_reset() is True
            assert meter.m_get_momentary_lufs() == meter.MIN_LUFS_DB
            assert (
                meter.m_process_block(np.zeros(256, dtype=np.float32), 256)
                == meter.MIN_LUFS_DB
            )
            assert meter.m_configure(0) is False
            assert meter.m_configure(True) is False
            assert meter.m_configure(4000) is False
            assert meter.m_configure(384000) is False
        except Exception:
            raise
        finally:
            pass
