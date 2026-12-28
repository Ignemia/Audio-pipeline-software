"""Unit tests for MeterBallisticsCalculator dBFS calculations and decay slope."""

import math

import numpy as np

from src.dsp_core import DspBaseConstants
from src.visualizer import MeterBallisticsCalculator


class TestMeterBallisticsCalculator:
    """Verifies dBFS level calculations, silence floor stability, and 60 dB/s decay slope."""

    def test_full_scale_and_half_scale_sine_levels(self) -> None:
        """Verify full-scale and half-scale sine Peak/RMS dBFS readings."""
        try:
            n = 4800
            t = np.arange(n, dtype=np.float64) / 48000.0
            sine_fs = np.sin(2.0 * math.pi * 1000.0 * t).astype(np.float32)

            peak_db, rms_db = MeterBallisticsCalculator.s_ComputeInstantDbfs(sine_fs)
            assert abs(peak_db - 0.0) < 0.05
            assert abs(rms_db - (-3.01)) < 0.05

            half_peak, half_rms = MeterBallisticsCalculator.s_ComputeInstantDbfs(sine_fs * 0.5)
            assert abs(half_peak - (-6.02)) < 0.05
            assert abs(half_rms - (-9.03)) < 0.05
        except Exception:
            raise
        finally:
            pass

    def test_silence_floor_produces_no_nan(self) -> None:
        """Verify all-zero input returns finite SILENCE_DBFS."""
        try:
            silence = np.zeros(128, dtype=np.float32)
            peak_db, rms_db = MeterBallisticsCalculator.s_ComputeInstantDbfs(silence)
            assert math.isfinite(peak_db)
            assert math.isfinite(rms_db)
            assert peak_db == DspBaseConstants.SILENCE_DBFS
            assert rms_db == DspBaseConstants.SILENCE_DBFS
        except Exception:
            raise
        finally:
            pass

    def test_decay_ballistics_60_db_per_second(self) -> None:
        """Verify exponential meter release decays at 60 dB/s and resets to floor."""
        try:
            meter = MeterBallisticsCalculator(decay_db_per_sec=60.0)
            loud = np.ones(128, dtype=np.float32)
            p0, _ = meter.m_update(loud, dt_sec=0.01)
            assert abs(p0 - 0.0) < 0.05

            silence = np.zeros(128, dtype=np.float32)
            p1, _ = meter.m_update(silence, dt_sec=0.5)
            assert abs(p1 - (-30.0)) < 0.05

            assert meter.m_reset() is True
            assert meter.m_get_smoothed_peak_dbfs() == DspBaseConstants.SILENCE_DBFS
        except Exception:
            raise
        finally:
            pass
