"""Unit tests for ITU-R BS.1770-4 / BS.1770-5 KWeightingLoudnessMeter."""

import math

import numpy as np
import pytest
from scipy import signal

from src.dsp_math import KWeightingLoudnessMeter


class TestKWeightingLoudnessMeter:
    """Multi-rate bilinear K-weighting calibration, 400 ms window, and stability guards."""

    CAL_FREQ_HZ: float = 997.0
    TARGET_LUFS_0DBFS_SINE: float = -3.0103
    TOLERANCE_LU: float = 0.05
    # ITU-R BS.1770-4 tables 1 and 2: the two K-weighting stages at 48 kHz.
    BS1770_SOS_48K: tuple[tuple[float, ...], ...] = (
        (
            1.53512485958697,
            -2.69169618940638,
            1.19839281085285,
            1.0,
            -1.69065929318241,
            0.73248077421585,
        ),
        (1.0, -2.0, 1.0, 1.0, -1.99004745483398, 0.99007225036621),
    )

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

    @staticmethod
    def c_FeedTone(meter: KWeightingLoudnessMeter, freq_hz: float) -> float:
        """Feed one second of a full-scale sine at 48 kHz and return the reading."""
        try:
            t = np.arange(48000, dtype=np.float64) / 48000.0
            sine = np.sin(2.0 * math.pi * freq_hz * t).astype(np.float32)
            for pos in range(0, sine.shape[0], 256):
                cnt = min(256, sine.shape[0] - pos)
                meter.m_process_block(sine[pos : pos + cnt], cnt)
            return meter.m_get_momentary_lufs()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("freq_hz", [50.0, 100.0, 10000.0])
    def test_weighting_follows_the_bs1770_table(self, freq_hz: float) -> None:
        """Away from 997 Hz the reading follows the standard's 48 kHz filters."""
        try:
            table = np.array(self.BS1770_SOS_48K)
            _, response = signal.sosfreqz(table, worN=[freq_hz], fs=48000)
            expected = -0.691 + 10.0 * math.log10(0.5 * abs(response[0]) ** 2)
            lufs = self.c_FeedTone(KWeightingLoudnessMeter(sample_rate=48000), freq_hz)
            assert abs(lufs - expected) <= self.TOLERANCE_LU
        except Exception:
            raise
        finally:
            pass

    def test_a_stopped_tone_leaves_the_400_ms_window(self) -> None:
        """200 ms after the tone half the window is left, 400 ms after it nothing but ringing."""
        try:
            meter = KWeightingLoudnessMeter(sample_rate=48000)
            full = self.c_FeedTone(meter, self.CAL_FREQ_HZ)
            silence = np.zeros(9600, dtype=np.float32)
            half = meter.m_process_block(silence, silence.shape[0])
            assert abs(half - (full - 10.0 * math.log10(2.0))) <= self.TOLERANCE_LU
            assert meter.m_process_block(silence, silence.shape[0]) < -40.0
        except Exception:
            raise
        finally:
            pass
